"""
The taste model: a score per image, learned from pairs "this one is better than that one".

    f_i = b*z_i + w.x_i + g(x_i) + e_i        P(i better than j) = sigmoid(f_i - f_j)

x_i  image vector (SigLIP2), centered, mean square length 1      z_i  first guess (SILVA or words), standardized
w is the general taste, g is a smooth function which differs from the general taste only near similar images (so dragons can be
judged by other rules than portraits, without telling the model what a dragon is), e_i is what the vector cannot express.
All have Gaussian priors, i.e. this is a Gaussian process on comparisons, solved by Laplace approximation in the space of judged
images. It also gives the uncertainty of each prediction, which is used to choose what to show first.
"""
import numpy as np
import scipy.sparse as sp
from scipy.linalg import cholesky, solve_triangular, cho_solve
from scipy.spatial.distance import cdist
from scipy.cluster.vq import kmeans2
from scipy.optimize import minimize
from scipy.special import expit

B_MEAN  = 1.0   # initially trust the first guess: 1 std of it = 1 logit
S_B     = 0.5   # prior variance of b     (so that the first guess can be overruled)
S_ALL   = 2.0   # prior variance of w
S_LOC   = 2.0   # prior variance of g
L2_LOC  = 0.5   # squared range of g; unrelated images have squared distance ~2
S_IMG   = 0.3   # prior variance of e_i
N_EXACT = 500   # up to this number of judged images the solution is exact (time ~ n^3), for more of them g is approximated by N_LOCAL points (time ~ n)
N_LOCAL = 256
W_AGREE = 0.2   # weight of a pair which the user has seen and left as it was, compared to 1 for a decision

def kernel(A, B):
    """Prior covariance of scores (without e_i); A,B are tuples (X, z)"""
    return S_ALL*(A[0] @ B[0].T) + S_LOC*np.exp(-0.5/L2_LOC*cdist(A[0], B[0], 'sqeuclidean')) + S_B*np.outer(A[1], B[1])

def features(C, B):
    """F such that F.F^T is approximately kernel(B, B); exact for the linear parts, g is represented by points C"""
    rbf = lambda A, B: np.exp(-0.5/L2_LOC*cdist(A, B, 'sqeuclidean')); return np.hstack([np.sqrt(S_ALL)*B[0], np.sqrt(S_B)*B[1][:, None], np.sqrt(S_LOC)*solve_triangular(cholesky(rbf(C, C) + 1e-6*np.eye(len(C)), lower=True), rbf(C, B[0]), lower=True).T])

def loglik(f, i, j, w, dense=True):
    """Log-likelihood of pairs i>j, its gradient and negative Hessian with respect to f"""
    d = f[i] - f[j]; p = 1/(1 + np.exp(-d)); n = len(f)
    g = np.bincount(i, w*(1-p), n) - np.bincount(j, w*(1-p), n)
    h = w*p*(1-p)
    if not dense: return -(w*np.logaddexp(0, -d)).sum(), g, sp.csr_matrix((np.concatenate([h, h, -h, -h]), (np.concatenate([i, j, i, j]), np.concatenate([i, j, j, i]))), (n, n))
    W = np.zeros((n, n))
    np.add.at(W, (i, i), h); np.add.at(W, (j, j), h); np.add.at(W, (i, j), -h); np.add.at(W, (j, i), -h)
    return -(w*np.logaddexp(0, -d)).sum(), g, W

def fit(A, i, j, w, tol=1e-6, niter=50, f0=None):
    """Newton iterations for the most probable scores of judged images A=(X,z), with f = m + L.u, K = L.L^T. f0 = initial guess"""
    n = len(A[1]); m = B_MEAN*A[1]; dense = n <= N_EXACT; C0 = None if dense else A[0][np.random.default_rng(0).choice(n, N_LOCAL, replace=False)]
    L = cholesky(kernel(A, A) + S_IMG*np.eye(n), lower=True) if dense else features(C0, A); I = np.eye(L.shape[1])
    u = np.zeros(L.shape[1]) if f0 is None or not dense else solve_triangular(L, f0 - m, lower=True)
    E, g, W = loglik(m + L @ u, i, j, w, dense); E -= 0.5*u @ u
    for it in range(niter):
        C = cholesky(I + L.T @ (W @ L), lower=True)
        du = cho_solve((C, True), L.T @ g - u); s = 1.0
        while True:   # step halving; the objective is concave, so this always ends
            un = u + s*du; En, gn, Wn = loglik(m + L @ un, i, j, w, dense); En -= 0.5*un @ un
            if En >= E - 1e-9: break
            s *= 0.5
            if s < 1e-6: raise RuntimeError(f"taste.fit(): no ascent direction in iteration {it}")
        u, E, g, W = un, En, gn, Wn
        if np.abs(s*du).max() < tol: return dict(A=A, L=L, u=u, C=cholesky(I + L.T @ (W @ L), lower=True), f=m + L @ u, points=C0)
    raise RuntimeError(f"taste.fit(): not converged in {niter} iterations")

def predict(post, B, own=None, std=True):
    """Mean and std (None if not std, which is faster) of scores of images B. `own[k]` = index of B[k] among the judged images, or -1 (needed for its e_i)"""
    m = B_MEAN*B[1]; v = S_ALL*(B[0]**2).sum(1) + S_LOC + S_B*B[1]**2 + S_IMG
    if post is None: return m, np.sqrt(v)
    if post['points'] is not None: F = features(post['points'], B); return m + F @ post['u'], np.sqrt((solve_triangular(post['C'], F.T, lower=True)**2).sum(0) + S_IMG) if std else None
    Kjb = kernel(post['A'], B); k = np.flatnonzero(own >= 0); Kjb[own[k], k] += S_IMG
    if not std: return m + solve_triangular(post['L'], post['u'], lower=True, trans='T') @ Kjb, None
    A = solve_triangular(post['L'], Kjb, lower=True)
    return m + A.T @ post['u'], np.sqrt(np.maximum(v - (A**2).sum(0) + (solve_triangular(post['C'], A, lower=True)**2).sum(0), 0))

def compress(post, npoint):
    """The mean score as an explicit formula b*z + w.x + sum_k a_k exp(-|x-C_k|^2/(2*L2_LOC)), without the judged images. b,w are exact, g(x) is projected to few points C_k, which are centers of clusters of judged images"""
    if post['points'] is not None:
        C0 = post['points']; d = C0.shape[1]; u = post['u']; rbf = lambda A, B: np.exp(-0.5/L2_LOC*cdist(A, B, 'sqeuclidean')); a = np.sqrt(S_LOC)*solve_triangular(cholesky(rbf(C0, C0) + 1e-6*np.eye(len(C0)), lower=True), u[d+1:], lower=True, trans='T')
        C, _ = kmeans2(C0, npoint, seed=0, minit='++'); return B_MEAN + np.sqrt(S_B)*u[d], np.sqrt(S_ALL)*u[:d], C, np.linalg.solve(rbf(C, C) + 1e-6*np.eye(len(C)), rbf(C, C0) @ a)
    X, z = post['A']; al = solve_triangular(post['L'], post['u'], lower=True, trans='T'); rbf = lambda A, B: np.exp(-0.5/L2_LOC*cdist(A, B, 'sqeuclidean'))
    C, _ = kmeans2(X, min(npoint, len(X)), seed=0, minit='++'); return B_MEAN + S_B*z @ al, S_ALL*X.T @ al, C, np.linalg.solve(rbf(C, C) + 1e-6*np.eye(len(C)), S_LOC*rbf(C, X) @ al)

def evaluate(t, X, p):
    """Score (up to a constant) of images with normalized vectors X and general first guess p, from a compiled taste t"""
    return X @ t['w'] + (t['b']*p if t['b'] else 0) + np.exp(-t['g']*cdist(X, t['C'], 'sqeuclidean')) @ t['a']

SHARES = {3: (.15, .7, .15), 4: (.1, .4, .4, .1), 5: (.05, .2, .5, .2, .05)}   # of ranks before the user decides anything: few best, few worst, most are average
N_SHARES = 20   # weight of SHARES, in decided images

def cuts(m, mu, ru, nrank):
    """Boundaries b_1 <= ... <= b_(nrank-1) of scores between ranks. m: scores of all images in the selection; mu, ru: scores and ranks of those decided by the user.
    b_k is where the number of decided images below it equals the number of those with rank <= k, so the sizes of ranks follow the user and need not be equal. SHARES act as N_SHARES more decisions"""
    r0 = np.searchsorted(np.cumsum(SHARES[nrank])[:-1], (np.argsort(np.argsort(m, kind='stable')) + .5)/len(m)) + 1
    s = np.concatenate([m, mu]); r = np.concatenate([r0, ru]); w = np.concatenate([np.full(len(m), N_SHARES/len(m)), np.ones(len(mu))]); o = np.argsort(s, kind='stable'); s = s[o]; c = np.cumsum(w[o]) - w[o]/2
    return np.interp([w[r <= k].sum() for k in range(1, nrank)], c, s)

def thresholds(m, r, w, n, center):
    """Boundaries b_1 < ... < b_(n-1) of scores between absolute ranks 1..n, from images with scores m, ranks r and weights w: P(rank <= k) = sigmoid(b_k - m). With few data they stay near equal steps around the `center`"""
    gap = 1.5; cut = lambda p: np.cumsum(np.concatenate([p[:1], np.exp(p[1:])]))
    def E(p): b = cut(p); B = np.concatenate([[-np.inf], b, [np.inf]]); P = expit(B[r] - m) - expit(B[r-1] - m); return -(w*np.log(np.maximum(P, 1e-12))).sum() + 0.5*((b.mean() - center)/2)**2 + 0.5*(((p[1:] - np.log(gap))/0.7)**2).sum()
    return cut(minimize(E, np.concatenate([[center - gap*(n-2)/2], np.full(n-2, np.log(gap))]), method='L-BFGS-B').x)

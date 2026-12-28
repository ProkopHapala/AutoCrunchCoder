
# Gaussian Integrals

Define Gaussian Functions shifted along x-axis and Laplacian of Gaussian

```Maxima
 -->	kill(all);
(%o0)	done
 -->	assume(wi>0,wj>0,r>0);
	fi(x,y,z):=exp(-wi*((x-r)^2+y^2+z^2));
	fj(x,y,z):=exp(-wj*(x^2        +y^2+z^2));
	Lfj(x,y,z):= diff(fj(x,y,z),x,2) + diff(fj(x,y,z),y,2) + diff(fj(x,y,z),z,2);
	
(%o1)	[wi>0,wj>0,r>0]

(%o2)	fi(x,y,z):=exp((-wi)*((x-r)^2+y^2+z^2))
(%o3)	fj(x,y,z):=exp((-wj)*(x^2+y^2+z^2))
(%o4)	Lfj(x,y,z):='diff(fj(x,y,z),x,2)+'diff(fj(x,y,z),y,2)+'diff(fj(x,y,z),z,2)
Overlap integral 
	# NOTE : this gaussian is not normalized !!!
 -->	sij(x,y,z) := factor( ratsimp( fi(x,y,z)*fj(x,y,z) ) ); 
	sij(x,y,z);
(%o5)	sij(x,y,z):=\#\{Lisp function\}(\#\{Lisp function\}(fi(x,y,z)*fj(x,y,z)))
(%o6)	%e^(-wj*z^2-wi*z^2-wj*y^2-wi*y^2-wj*x^2-wi*x^2+2*r*wi*x-r^2*wi)
 -->	Sij :factor( ratsimp( integrate( integrate(  integrate( sij(x,y,z), x, -inf,+inf ), y, -inf,+inf ), z, -inf,+inf ) ) );
(%o7)	(%pi^(3/2)*%e^(-(r^2*wi*wj)/(wj+wi)))/(wj+wi)^(3/2)
Kinetic energy density to be integrated :
 -->	tij(x,y,z) := factor( ratsimp( fi(x,y,z)*Lfj(x,y,z) ) );
	tij(x,y,z);
(%o8)	tij(x,y,z):=\#\{Lisp function\}(\#\{Lisp function\}(fi(x,y,z)*Lfj(x,y,z)))
(%o9)	2*wj*(2*wj*z^2+2*wj*y^2+2*wj*x^2-3)*%e^(-wj*z^2-wi*z^2-wj*y^2-wi*y^2-wj*x^2-wi*x^2+2*r*wi*x-r^2*wi)
 -->	Tij :factor( ratsimp( integrate(   integrate(  integrate( tij(x,y,z), x, -inf,+inf), y, -inf,+inf ), z, -inf,+inf ) ) );
(%o10)	(2*%pi^(3/2)*wi*wj*(2*r^2*wi*wj-3*wj-3*wi)*%e^(-(r^2*wi*wj)/(wj+wi)))/(wj+wi)^(7/2)
Tij/Sij   ( Kinetic Energy / Overlap )
 -->	tau :factor( ratsimp(Tij/Sij) ) ;
(%o11)	(2*wi*wj*(2*r^2*wi*wj-3*wj-3*wi))/(wj+wi)^2
Tranfrom w into size s
	see https://en.wikipedia.org/wiki/Gaussian_function
 -->	eq_wi: wi=1/( 2*si^2); eq_wj: wj=1/( 2*sj^2 ); assume(si>0,sj>0);
(%o12)	wi=1/(2*si^2)
(%o13)	wj=1/(2*sj^2)
(%o14)	[si>0,sj>0]
 -->	tau_s :factor(ratsimp(subst( [eq_wi,eq_wj], tau )));
(%o15)	-(3*sj^2+3*si^2-r^2)/(sj^2+si^2)^2
 -->	Sij_s :factor(ratsimp(subst( [eq_wi,eq_wj], Sij )));
(%o16)	(2^(3/2)*%pi^(3/2)*si^3*sj^3*%e^(-r^2/(2*sj^2+2*si^2)))/(sj^2+si^2)^(3/2)
 -->	Tij_s :factor(ratsimp(subst( [eq_wi,eq_wj], Tij )));
(%o17)	-(2^(3/2)*%pi^(3/2)*si^3*sj^3*(3*sj^2+3*si^2-r^2)*%e^(-r^2/(2*sj^2+2*si^2)))/(sj^2+si^2)^(7/2)
 -->	eq_s : si=sj; 
	eq_r0 :r=0;
	Sij_0 : factor(ratsimp(subst( [eq_s,eq_r0],Sij_s)));
(%o18)	si=sj

(%o19)	r=0

(%o20)	%pi^(3/2)*sj^3
 -->	factor( ratsimp( diff( Sij_0, sj ) ) ); 
(%o21)	3*%pi^(3/2)*sj^2
 -->	Tij_0 :factor(ratsimp(subst( [eq_s,eq_r0], Tij_s )));
(%o22)	-(3*%pi^(3/2)*sj)/2
 -->	tau_0: Tij_0/Sij_0;
(%o23)	-3/(2*sj^2)
 -->	factor( ratsimp( diff( Tij_0, sj ) ) );
	factor( ratsimp( diff( Tij_0, sj )/Sij_0 ) );  
(%o24)	-(3*%pi^(3/2))/2
(%o25)	-3/(2*sj^3)
Forces     dS/ds    and dS/dr 
 -->	factor( ratsimp( diff( Sij_s, si ) ) );
	factor( ratsimp( diff( Sij_s, si ) )/Sij_s );
(%o26)	(2^(3/2)*%pi^(3/2)*si^2*sj^3*(3*sj^4+3*si^2*sj^2+r^2*si^2)*%e^(-r^2/(2*sj^2+2*si^2)))/(sj^2+si^2)^(7/2)
(%o27)	(3*sj^4+3*si^2*sj^2+r^2*si^2)/(si*(sj^2+si^2)^2)
 -->	factor( ratsimp( diff( Sij_s, r ) ) );
	factor( ratsimp( diff( Sij_s, r ) )/Sij_s );
(%o28)	-(2^(3/2)*%pi^(3/2)*r*si^3*sj^3*%e^(-r^2/(2*sj^2+2*si^2)))/(sj^2+si^2)^(5/2)
(%o29)	-r/(sj^2+si^2)
Forces     dT/ds    and dT/dr 
 -->	factor( ratsimp( diff( Tij_s, si ) ) );
	factor( ratsimp( diff( Tij_s, si ) )/Sij_s );
(%o30)	-(2^(3/2)*%pi^(3/2)*si^2*sj^3*(9*sj^6+12*si^2*sj^4-3*r^2*sj^4-3*si^4*sj^2+4*r^2*si^2*sj^2-6*si^6+7*r^2*si^4-r^4*si^2)*%e^(-r^2/(2*sj^2+2*si^2)))/(sj^2+si^2)^(11/2)
(%o31)	-(9*sj^6+12*si^2*sj^4-3*r^2*sj^4-3*si^4*sj^2+4*r^2*si^2*sj^2-6*si^6+7*r^2*si^4-r^4*si^2)/(si*(sj^2+si^2)^4)
 -->	factor( ratsimp( diff( Tij_s, r ) ) );
	factor( ratsimp( diff( Tij_s, r ) )/Sij_s );
(%o32)	(2^(3/2)*%pi^(3/2)*r*si^3*sj^3*(5*sj^2+5*si^2-r^2)*%e^(-r^2/(2*sj^2+2*si^2)))/(sj^2+si^2)^(9/2)
(%o33)	(r*(5*sj^2+5*si^2-r^2))/(sj^2+si^2)^3
Forces     dTau/ds    and dTau/dr 
 -->	factor( ratsimp( diff( tau_s, si ) ) );
(%o34)	(2*si*(3*sj^2+3*si^2-2*r^2))/(sj^2+si^2)^3
 -->	factor( ratsimp( diff( tau_s, r ) ) );
(%o35)	(2*r)/(sj^2+si^2)^2
Product Gaussian position and size 
 -->	wij : wi + wj;
	Xij_ : (wi*X_i + wj*X_j)/(wij);
	sij_ : 1/(sqrt(wij*2));
(%o53)	wj+wi

(%o54)	(X_j*wj+X_i*wi)/(wj+wi)
(%o55)	1/(sqrt(2)*sqrt(wj+wi))
 -->	s_ij :factor(ratsimp(subst( [eq_wi,eq_wj], sij_ )));
(%o56)	(si*sj)/sqrt(sj^2+si^2)
 -->	X_ij:factor(ratsimp(subst( [eq_wi,eq_wj], Xij_ )));
(%o57)	(X_i*sj^2+X_j*si^2)/(sj^2+si^2)
 -->	dsij_dsi: factor(ratsimp(diff(s_ij,si)));
(%o58)	sj^3/(sj^2+si^2)^(3/2)
 -->	dXij_dsi: factor(ratsimp(diff(X_ij,si)));
(%o59)	(2*(X_j-X_i)*si*sj^2)/(sj^2+si^2)^2
 -->	dXij_dXi: factor(ratsimp(diff(X_ij,X_i)));
(%o60)	sj^2/(sj^2+si^2)
```

## Kinetic Energy

 -->	assume(w1>0,w2>0,x1>0);
	f1(x,y,z):=exp(-w1*((x-x1)^2+y^2+z^2));
	f2(x,y,z):=exp(-w2*(x^2+y^2+z^2));
	Lf2(x,y,z):=diff(f2(x,y,z),x,2) + diff(f2(x,y,z),y,2) + diff(f2(x,y,z),z,2);
	t12(x,y,z):=f1(x,y,z)*Lf2(x,y,z);
(%o1)	[w1>0,w2>0,x1>0]

(%o2)	f1(x,y,z):=exp((-w1)*((x-x1)^2+y^2+z^2))
(%o3)	f2(x,y,z):=exp((-w2)*(x^2+y^2+z^2))
(%o4)	Lf2(x,y,z):='diff(f2(x,y,z),x,2)+'diff(f2(x,y,z),y,2)+'diff(f2(x,y,z),z,2)
(%o5)	t12(x,y,z):=f1(x,y,z)*Lf2(x,y,z)
Substitute to polar :
 -->	t12_(x,y,z):=ev( t12(x,y,z) );
(%o6)	t12_(x,y,z):=ev(t12(x,y,z))
 -->	t12_(x,y,z);
(%o7)	(4*w2^2*z^2*%e^(-w2*(z^2+y^2+x^2))+4*w2^2*y^2*%e^(-w2*(z^2+y^2+x^2))+4*w2^2*x^2*%e^(-w2*(z^2+y^2+x^2))-6*w2*%e^(-w2*(z^2+y^2+x^2)))*%e^(-w1*(z^2+y^2+(x-x1)^2))
 -->	t12_(x,y,z) := (4*w2^2*z^2*%e^(-w2*(z^2+y^2+x^2))+4*w2^2*y^2*%e^(-w2*(z^2+y^2+x^2))+4*w2^2*x^2*%e^(-w2*(z^2+y^2+x^2))-6*w2*%e^(-w2*(z^2+y^2+x^2)))*%e^(-w1*(z^2+y^2+(x-x1)^2));
(%o8)	t12_(x,y,z):=(4*w2^2*z^2*%e^((-w2)*(z^2+y^2+x^2))+4*w2^2*y^2*%e^((-w2)*(z^2+y^2+x^2))+4*w2^2*x^2*%e^((-w2)*(z^2+y^2+x^2))+(-6)*w2*%e^((-w2)*(z^2+y^2+x^2)))*%e^((-w1)*(z^2+y^2+(x-x1)^2))
 -->	[y,z]:[r*cos(phi),r*sin(phi)];
(%o9)	[cos(phi)*r,sin(phi)*r]
Kinetic energy density to be integrated :
 -->	t12_ (x,y,z);
(%o10)	(4*w2^2*x^2*%e^(-w2*(x^2+sin(phi)^2*r^2+cos(phi)^2*r^2))+4*sin(phi)^2*r^2*w2^2*%e^(-w2*(x^2+sin(phi)^2*r^2+cos(phi)^2*r^2))+4*cos(phi)^2*r^2*w2^2*%e^(-w2*(x^2+sin(phi)^2*r^2+cos(phi)^2*r^2))-6*w2*%e^(-w2*(x^2+sin(phi)^2*r^2+cos(phi)^2*r^2)))*%e^(-w1*((x-x1)^2+sin(phi)^2*r^2+cos(phi)^2*r^2))
 -->	assume(w2>0);
	Ir(x) := integrate( integrate( t12_(x,y,z) * r, r, 0,+inf ), phi, 0, 2*%pi );
(%o11)	[redundant]

(%o12)	Ir(x):=integrate(integrate(t12_(x,y,z)*r,r,0,inf),phi,0,2*%pi)
 -->	Ir_(x) := ratsimp(factor(Ir(x))) ;
(%o13)	Ir_(x):=\#\{Lisp function\}(\#\{Lisp function\}(Ir(x)))
 -->	Ir_(x) ;
"Is "(-sin(phi)^2-cos(phi)^2)*w2+(-sin(phi)^2-cos(phi)^2)*w1" negative or zero?"negative;
"Is "(sin(phi)^2+cos(phi)^2)*w2+(sin(phi)^2+cos(phi)^2)*w1" positive or zero?"positive;
"Is "cos(phi)" zero or nonzero?"nonzero;
"Is "sin(phi)" zero or nonzero?"nonzero;
"Is "x" zero or nonzero?"nonzero;
(%o14)	(((4*%pi*w2^3+4*%pi*w1*w2^2)*x^2-2*%pi*w2^2-6*%pi*w1*w2)*%e^(-w1*x1^2+2*w1*x*x1-w2*x^2-w1*x^2))/(w2^2+2*w1*w2+w1^2)
 -->	Ix(x) := (((4*%pi*w2^3+4*%pi*w1*w2^2)*x^2-2*%pi*w2^2-6*%pi*w1*w2)*%e^(-w1*x1^2+2*w1*x*x1-w2*x^2-w1*x^2))/(w2^2+2*w1*w2+w1^2);
(%o15)	Ix(x):=(((4*%pi*w2^3+4*%pi*w1*w2^2)*x^2-2*%pi*w2^2+(-6)*%pi*w1*w2)*%e^((-w1)*x1^2+2*w1*x*x1+(-w2)*x^2+(-w1)*x^2))/(w2^2+2*w1*w2+w1^2)
 -->	I(x) := integrate( Ix(x), x, -inf, inf );
(%o16)	I(x):=integrate(Ix(x),x,-inf,inf)
 -->	factor(ratsimp(factor(I(x))));
(%o17)	(2*%pi^(3/2)*w1*w2*(2*w1*w2*x1^2-3*w2-3*w1)*%e^(-(w1*w2*x1^2)/(w2+w1)))/(w2+w1)^(7/2)



## eFF Pauli potential in Gaussain Basis

Apuli potential according to Eq.23 in  http://aip.scitation.org/doi/10.1063/1.3272671  
 -->	r2  : r*r   ;
	si2  : si*si;
	sj2  : sj*sj;
	sij   : si*sj;
	si2sj2 : si2 + sj2;
	invsi2sj2 :  1/si2sj2;
	denom_sij  : sij*invsi2sj2;
	denom_sij3 : denom_sij*denom_sij*denom_sij;
	expr        : exp( -r2 * invsi2sj2 );
	expr2       : expr*expr;;
(%o1)	r^2
(%o2)	si^2
(%o3)	sj^2
(%o4)	si·sj

(%o5)	sj^2+si^2
(%o6)	1/(sj^2+si^2)
(%o7)	si·sj/(sj^2+si^2)
(%o8)	si^3·sj^3/(sj^2+si^2)^3
(%o9)	%e^(-(r^2/(sj^2+si^2)))
(%o10)	%e^(-(2·r^2/(sj^2+si^2)))

Kinetic Energy Difference (Detla T)
 -->	T : (3/2)*( si2sj2/(sij*sij)  )   -   ( 6*si2sj2-4*r2 )*invsi2sj2*invsi2sj2;
(%o11)	3·(sj^2+si^2)/2·si^2·sj^2-(6·(sj^2+si^2)-4·r^2)/(sj^2+si^2)^2
 -->	T1: (3*(sj^2+si^2))/(2*si^2*sj^2);
	T2: - ( 6*si2sj2-4*r**2 )*invsi2sj2*invsi2sj2;
(%o12)	3·(sj^2+si^2)/2·si^2·sj^2
(%o13)	(4·r^2-6·(sj^2+si^2))/(sj^2+si^2)^2
 -->	dT_dsi : factor(ratsimp(diff( T, si ))); 
	dT_dsj : factor(ratsimp(diff( T, sj )));
	dT_dr : factor(ratsimp(diff( T, r )));
(%o14)	-((3·sj^6+9·si^2·sj^4-3·si^4·sj^2-9·si^6+16·r^2·si^4)/si^3·(sj^2+si^2)^3)
(%o15)	(9·sj^6+3·si^2·sj^4-16·r^2·sj^4-9·si^4·sj^2-3·si^6)/sj^3·(sj^2+si^2)^3
(%o16)	8·r/(sj^2+si^2)^2
 -->	factor( ratsimp( (3*sj^6+9*si^2*sj^4-3*si^4*sj^2-9*si^6) ) );
(%o59)	3·(sj-si)·(sj+si)·(sj^2+si^2)·(sj^2+3·si^2)
 -->	r2: r*r;
	si2: si^2; 
	sj2: sj^2; 
	si2sj2:  si2+sj2; 
	inv_si2: 1/si2; 
	inv_sj2: 1/sj2;
	inv_si: 1/si;
	inv_sj: 1/sj; 
	inv_si2sj2: 1/si2sj2;
	T_:  (3/2)*si2sj2*inv_si2*inv_sj2 - ( 6*si2sj2-4*r2 )*inv_si2sj2*inv_si2sj2;
	dT_dsi_:   (  -3*(sj2-si2)*(si2+sj2)*(sj2+3*si2)  -  16*r2*si2*si2  )* (inv_si*inv_si2sj2)^3; 
	dT_dsj_ : (  -3*(si2-sj2)*(si2+sj2)*(si2+3*sj2)  -  16*r2*sj2*sj2  )* (inv_sj*inv_si2sj2)^3; 
	dT_dr_ : 8*r*inv_si2sj2*inv_si2sj2; 
	print("=============");
	T_rest: ratsimp( expand(T)-expand(T_) ); 
	T_rest: factor( ratsimp( expand(dT_dsi)-expand(dT_dsi_) ) ); 
	T_rest: factor(  ratsimp( expand(dT_dsj)-expand(dT_dsj_) ) ); 
	dT_dr_rest: ratsimp( expand(dT_dr)-expand(dT_dr_) );
(%o216)	r^2
(%o217)	si^2
(%o218)	sj^2
(%o219)	sj^2+si^2
(%o220)	1/si^2
(%o221)	1/sj^2
(%o222)	1/si
(%o223)	1/sj
(%o224)	1/(sj^2+si^2)
(%o225)	3·(sj^2+si^2)/2·si^2·sj^2-(6·(sj^2+si^2)-4·r^2)/(sj^2+si^2)^2
(%o226)	(-(3·(sj^2-si^2)·(sj^2+si^2)·(sj^2+3·si^2))-16·r^2·si^4)/si^3·(sj^2+si^2)^3
(%o227)	(-(16·r^2·sj^4)-3·(si^2-sj^2)·(sj^2+si^2)·(3·sj^2+si^2))/sj^3·(sj^2+si^2)^3
(%o228)	8·r/(sj^2+si^2)^2
"============="" "

(%o229)	"============="

(%o230)	0

(%o231)	0

(%o232)	0

(%o233)	0
 -->	dT1_dsi : factor(ratsimp(diff( T1, si ))); 
	dT2_dsi : factor(ratsimp(diff( T2, si ))); 
(%o36)	-(3/si^3)
(%o37)	4·si·(3·sj^2+3·si^2-4·r^2)/(sj^2+si^2)^3
Overlap (S)
Overlap (2S^2) and derivatives by si,sj,r
 -->	S22 : 8*denom_sij3*expr2;
(%o38)	8·si^3·sj^3·%e^(-(2·r^2/(sj^2+si^2)))/(sj^2+si^2)^3
 -->	dS22_dsi : factor(ratsimp(diff( S22, si ))); 
	dS22_dsj : factor(ratsimp(diff( S22, sj )));
	dS22_dr   : factor(ratsimp(diff( S22, r )));
(%o39)	8·si^2·sj^3·(3·sj^4-3·si^4+4·r^2·si^2)·%e^(-(2·r^2/(sj^2+si^2)))/(sj^2+si^2)^5
(%o40)	-(8·si^3·sj^2·(3·sj^4-4·r^2·sj^2-3·si^4)·%e^(-(2·r^2/(sj^2+si^2)))/(sj^2+si^2)^5)
(%o41)	-(32·r·si^3·sj^3·%e^(-(2·r^2/(sj^2+si^2)))/(sj^2+si^2)^4)
 -->	dS22_dsi_S22 : factor(ratsimp( dS22_dsi/S22 )); 
	dS22_dsj_S22 : factor(ratsimp( dS22_dsj/S22 ));
	dS22_dr_S22   : factor(ratsimp(dS22_dr/S22 ));
(%o42)	(3·sj^4-3·si^4+4·r^2·si^2)/si·(sj^2+si^2)^2
(%o43)	-((3·sj^4-4·r^2·sj^2-3·si^4)/sj·(sj^2+si^2)^2)
(%o44)	-(4·r/(sj^2+si^2))
E Pauli (uu) vs  (ud) and derivatives s22,t

 -->	Euu :  s22 * t* ( -rho*s22 + (rho - 2)  )/( s22*s22 - 1  ) ;
	Eud :   -rho*t*s22/ ( s22  + 1);
	
(%o45)	s22·(-(rho·s22)+rho-2)·t/(s22^2-1)
(%o46)	-(rho·s22·t/(s22+1))
 -->	Euu_dT :   factor(ratsimp(diff( Euu, t )));  
	Euu_dS :   factor(ratsimp(diff( Euu, s22 ))); 
(%o47)	-(s22·(rho·s22-rho+2)/(s22-1)·(s22+1))
(%o48)	-((rho·s22^2-2·s22^2-2·rho·s22+rho-2)·t/(s22-1)^2·(s22+1)^2)
 -->	Eud_dT :   factor(ratsimp(diff( Eud, t )));  
	Eud_dS :   factor(ratsimp(diff( Eud, s22 ))); 
(%o49)	-(rho·s22/(s22+1))
(%o50)	-(rho·t/(s22+1)^2)
E Pauli (uu) vs  (ud) limits for r=0,si=sj
 -->	Euu_ :  S22 * T* ( -rho*S22 + (rho - 2)  )/( S22^2 - 1  ) ;
	Eud_ :   -rho*T*S22/ ( S22  + 1);
	
(%o51)	8·si^3·sj^3·(3·(sj^2+si^2)/2·si^2·sj^2-(6·(sj^2+si^2)-4·r^2)/(sj^2+si^2)^2)·%e^(-(2·r^2/(sj^2+si^2)))·(-(8·rho·si^3·sj^3·%e^(-(2·r^2/(sj^2+si^2)))/(sj^2+si^2)^3)+rho-2)/(sj^2+si^2)^3·(64·si^6·sj^6·%e^(-(4·r^2/(sj^2+si^2)))/(sj^2+si^2)^6-1)
(%o52)	-(8·rho·si^3·sj^3·(3·(sj^2+si^2)/2·si^2·sj^2-(6·(sj^2+si^2)-4·r^2)/(sj^2+si^2)^2)·%e^(-(2·r^2/(sj^2+si^2)))/(sj^2+si^2)^3·(8·si^3·sj^3·%e^(-(2·r^2/(sj^2+si^2)))/(sj^2+si^2)^3+1))
 -->	Euu_sisj: subst([si=sj], Euu_ ); 
	Eud_sisj: subst([si=sj], Eud_ );
(%o53)	(3/sj^2-(12·sj^2-4·r^2)/4·sj^4)·%e^(-(r^2/sj^2))·(-(rho·%e^(-(r^2/sj^2)))+rho-2)/(%e^(-(2·r^2/sj^2))-1)
(%o54)	-(rho·(3/sj^2-(12·sj^2-4·r^2)/4·sj^4)·%e^(-(r^2/sj^2))/(%e^(-(r^2/sj^2))+1))
 -->	Euu_sisj_r0: limit(Euu_sisj, r, 0 ); 
	Eud_sisj_r0: limit(Eud_sisj, r, 0 );
(%o55)	1/sj^2
(%o56)	0
 -->	Euu_r0: factor(ratsimp(limit(Euu_, r, 0 ))); 
	Eud_r0: factor(limit(Eud_, r, 0 ));
(%o57)	-(12·si·sj·(rho·sj^6-2·sj^6+3·rho·si^2·sj^4-6·si^2·sj^4-8·rho·si^3·sj^3+3·rho·si^4·sj^2-6·si^4·sj^2+rho·si^6-2·si^6)/(sj^2+si^2)·(sj^4-2·si·sj^3+6·si^2·sj^2-2·si^3·sj+si^4)·(sj^4+2·si·sj^3+6·si^2·sj^2+2·si^3·sj+si^4))
(%o58)	-(12·rho·si·sj·(sj-si)^2/(sj^2+si^2)·(sj^4-2·si·sj^3+6·si^2·sj^2-2·si^3·sj+si^4))


# Spherical Harmonics / Multiploles

 -->	sph(l, m ) := block(
	    [P_lm],
	    assume(theta>0,sin(theta)>0),
	    A: (2*l + 1) * factorial(l - m) / (4 * %pi * factorial(l + m)),
	   /* P_lm:  ratsimp( subst( abs(sin(theta)), sin(theta), trigsimp( assoc_legendre_p(l, m, cos(theta))) ) ), */
	   P_lm:  ratsimp( trigsimp( assoc_legendre_p(l, m, cos(theta))) ),
	    /*P_lm:  assoc_legendre_p(l, m, C ) ,*/
	   printf(true, "====: ~a~%", A ),
	   printf(true, "====: ~a~%",  P_lm )
	);
(%o1)	sph(l,m):=block([P_lm],assume(theta>0,sin(theta)>0),A:(2·l+1)·(l-m)!/4·π·(l+m)!,P_lm:ratsimp(trigsimp(P[l]^m(cos(theta)))),printf(true,"====: ~a~%",A),printf(true,"====: ~a~%",P_lm))
 -->	 sph(0, 0);
====: 1/(4*%pi)

====: 1

(%o2)	false
 -->	 sph(1, 0);  sph(1, 1);
====: 3/(4*%pi)

====: cos(theta)

(%o3)	false

====: 3/(8*%pi)

====: -sin(theta)

(%o4)	false
 -->	sph(2, 0);  sph(2, 1); sph(2, 2);
====: 5/(4*%pi)

====: (3*cos(theta)^2-1)/2

(%o5)	false

====: 5/(24*%pi)

====: -3*cos(theta)*sin(theta)

(%o6)	false

====: 5/(96*%pi)

====: 3*sin(theta)^2

(%o7)	false








# Matching Lorenz like function

 -->	factor( expand(1-x^2*(3-2*x)) );
	factor( expand(1-x^3*(6*x^2-15*x+10)) );
(%o34)	(x-1)^2·(2·x+1)
(%o35)	-(x-1)^3·(6·x^2+3·x+1)
 -->	 
	Lf: 1/( w*x^2 + 1 );
	L1x2: Lf*(1-x^2) ;
	L1x4: Lf*(1-x^4);
	L0x4: Lf*(1-x^2)^2;
	L0x6: Lf*(1-x^2)^3;
	L0sm: Lf*(x-1)^2*(2*x+1);
	L0sm2: Lf*(1-x)^3*(6*x^2+3*x+1);
	
(%o43)	1/(w·x^2+1)
(%o44)	(1-x^2)/(w·x^2+1)
(%o45)	(1-x^4)/(w·x^2+1)
(%o46)	(1-x^2)^2/(w·x^2+1)
(%o47)	(1-x^2)^3/(w·x^2+1)
(%o48)	(x-1)^2·(2·x+1)/(w·x^2+1)
(%o49)	(1-x)^3·(6·x^2+3·x+1)/(w·x^2+1)
 -->	L;
(%o50)	L
 -->	block([w: 10.0],
	    wxplot2d([L1x2, L1x4, L0x4,L0x6,L0sm,L0sm2 ], [x, -0.2, 1.2], [legend, "L1x2", "L1x4", "L0x4","L0x6","L0sm","L0sm2"])
	);
	
(%t51)	 (Graphics) 
(%o51)	
 -->	f:Lf;dL: diff(f,x,1); ddL: diff(f,x,2); ratsimp(ev(dL,x=1)); ratsimp(ev(ddL,x=0));
(%o30)	1/(w·x^2+1)
(%o31)	-(2·w·x/(w·x^2+1)^2)
(%o32)	8·w^2·x^2/(w·x^2+1)^3-2·w/(w·x^2+1)^2
(%o33)	-(2·w/(w^2+2·w+1))
(%o34)	-(2·w)
 -->	f:factor(L1x2);dL: factor(ratsimp(diff(f,x,1))); ddL: factor(ratsimp(diff(f,x,2))); ratsimp(ev(dL,x=1)); ratsimp(ev(ddL,x=0));
(%o35)	-((x-1)·(x+1)/(w·x^2+1))
(%o36)	-(2·(w+1)·x/(w·x^2+1)^2)
(%o37)	2·(w+1)·(3·w·x^2-1)/(w·x^2+1)^3
(%o38)	-(2/(w+1))
(%o39)	-(2·w)-2
 -->	f:factor(L1x4);dL: factor(ratsimp(diff(f,x,1))); ddL: factor(ratsimp(diff(f,x,2))); ratsimp(ev(dL,x=1)); ratsimp(ev(ddL,x=0));
(%o40)	-((x-1)·(x+1)·(x^2+1)/(w·x^2+1))
(%o41)	-(2·x·(w·x^4+2·x^2+w)/(w·x^2+1)^2)
(%o42)	-(2·
(w^2·x^6+3·w·x^4-3·w^2·x^2+6·x^2+w)/(w·x^2+1)^3)
(%o43)	-(4/(w+1))
(%o44)	-(2·w)
 -->	f:factor(L0x4);dL: factor(ratsimp(diff(f,x,1))); ddL: factor(ratsimp(diff(f,x,2))); ratsimp(ev(dL,x=1)); ratsimp(ev(ddL,x=0));
(%o45)	(x-1)^2·(x+1)^2/(w·x^2+1)
(%o46)	2·(x-1)·x·(x+1)·(w·x^2+w+2)/(w·x^2+1)^2
(%o47)	2·(w^2·x^6+3·w·x^4+3·w^2·x^2+6
·w·x^2+6·x^2-w-2)/(w·x^2+1)^3
(%o48)	0

(%o49)	-(2·w)-4
 -->	process_function( f_symb, x, S ) := block(
	    [df, ddf, df1, ddf0, df_s, ddf_s ],
	    f:ev(f_symb),
	    f_name: symbol_name(f_symb),
	    df: diff(f, x),
	    ddf: diff(f,x,2),
	    df1: ev( df, x=1 ),
	    ddf0: ev( ddf, x=0 ),
	    df_s: factor( ratsubst( L, S, df)),
	    ddf_s: factor( ratsubst( L, S, ddf)),
	    
	    printf(true, "====: ~a~%", f_name ),
	    printf(true, "f: ~a~%", f),
	    printf(true, "df(x=1): ~a~%", df1),
	    printf(true, "ddf(x=0): ~a~%", ddf0),
	    printf(true, "df{S}: ~a~%", df_s),
	    printf(true, "ddf{S}: ~a~%", ddf_s),
	    
	    return( [df1,ddf0, df_s, ddf_s] )
	);
(%o54)	process_function(f_symb,x,S):=block([df,ddf,df1,ddf0,df_s,ddf_s],f:ev(f_symb),f_name:symbol_name(f_symb),df:'diff(f,x,1),ddf:'diff(f,x,2),df1:ev(df,x=1),ddf0:ev(ddf,x=0),df_s:factor(ratsubst(L,S,df)),ddf_s:factor(ratsubst(L,S,ddf)),printf(true,"====: ~a~%",f_name),printf(true,"f: ~a~%",f),printf(true,"df(x=1): ~a~%",df1),printf(true,"ddf(x=0): ~a~%",ddf0),printf(true,"df{S}: ~a~%",df_s),printf(true,"ddf{S}: ~a~%",ddf_s),
return([df1,ddf0,df_s,ddf_s]))
 -->	funcs : ['L1x2,'L1x4,'L0x4,'L0x6,'L0sm,'L0sm2];
	 process_function:map(lambda([f], process_function(f, x, Lf)), funcs );
(%o55)	[L1x2,L1x4,L0x4,L0x6,L0sm
,L0sm2]
====: symbol_name(L1x2)

f: (1-x^2)/(w*x^2+1)

df(x=1): -2/(w+1)

ddf(x=0): (-2*w)-2

df{S}: -2*L^2*(w+1)*x

ddf{S}: -2*L^2*(4*L-3)*(w+1)

====: symbol_name(L1x4)

f: (1-x^4)/(w*x^2+1)

df(x=1): -4/(w+1)

ddf(x=0): -2*w

df{S}: -2*L^2*x*(w*x^4+2*x^2+w)

ddf{S}: -2*L^3*(w^2*x^6+3*w*x^4-3*w^2*x^2+6*x^2+w)

====: symbol_name(L0x4)

f: (1-x^2)^2/(w*x^2+1)

df(x=1): 0

ddf(x=0): (-2*w)-4

df{S}: 2*L^2*(x-1)*x*(x+1)*(w*x^2+w+2)

ddf{S}: 2*L^3*(w^2*x^6+3*w*x^4+3*w^2*x^2+6*w*x^2+6*x^2-w-2)

====: symbol_name(L0x6)

f: (1-x^2)^3/(w*x^2+1)

df(x=1): 0

ddf(x=0): (-2*w)-6

df{S}: -2*L^2*(x-1)^2*x*(x+1)^2*(2*w*x^2+w+3)

ddf{S}: -2*L^3*(x-1)*(x+1)*(6*w^2*x^6+3*w^2*x^4+17*w*x^4+3*w^2*x^2+8*w*x^2+15*x^2-w-3)

====: symbol_name(L0sm)

f: ((x-1)^2*(2*x+1))/(w*x^2+1)

df(x=1): 0

ddf(x=0): (-2*w)-6

df{S}: 2*L^2*(x-1)*x*(w*x^2+w*x+w+3)

ddf{S}: 2*L^2*(8*L*x-2*x-4*L*w+3*w-12*L+9)

====: symbol_name(L0sm2)

f: ((1-x)^3*(6*x^2+3*x+1))/(w*x^2+1)

df(x=1): 0

ddf(x=0): -2*w

df{S}: -2*L^2*(x-1)^2*x*(9*w*x^3+3*w*x^2+2*w*x+15*x+w)

ddf{S}: -2*L^3*(x-1)*(18*w^2*x^6+3*w^2*x^5+3*w^2*x^4+54*w*x^4+3*w^2*x^3+9*w*x^3+3*w^2*x^2-w*x^2+60*x^2-w*x-30*x-w)

(%o56)	[[-2/(w+1),-2·w-2,-2·L^2·
(w+1)·x,-2·L^2·(4·L-3)·(w+1)],[-
4/(w+1),-2·w,-2·L^2·x·(w·x^4+2·x^2+w),-2·L^3·(w^2·x^6+3·w·x^4-3·w^2·x^2+6·x^2+w)],[0,-2·w-4,2·L^2·(x-1)·x·(x+1)·(w·x^2+w+2),2·L^3·(w^2·x^6+3·w·x^4+3·
w^2·x^2+6·w·x^2+6·x^2-w-2)],[0,-2·w
-6,-2·L^2·(x-1)^2·x·(x+1)^2·
(2·w·x^2+w+3),-2·L^3·(x-1)·(x+1)·(6·w^2·x^6+3·w^2·x^4+17·w·x^4+3·w^2·x^2+
8·w·x^2+15·x^2-w-3)],
[0,-2·w-6,2·
L^2·(x-1)·x·(w·x^2+w·x+w+3),2·L^2·(8
·L·x-2·x-4·L·w+3·w-12·L+9)],[0,-
2·w,-2·L^2·(x-1)^2·x·
(9·w·x^3+3·w·x^2+2·w·x+15·x+w),-2·
L^3·(x-1)·(18·w^2·x^6+3·w^2·x^5+3·w^2·
x^4+54·w·x^4+3·w^2·x^3+9·w·x^3+3·w^2·
x^2-w·x^2+60·x^2-w·x-30·x-w)]]
 -->	factor( expand( (x-1)^2*x*(9*w*x^3+3*w*x^2+2*w*x+15*x+w) ) ); factor( expand( (x-1)*x*(w*x^2+w*x+w+3) ) ); factor( expand( (x-1)^2*x*(x+1)^2*(2*w*x^2+w+3) ) );
(%o58)	(x-1)^2·x·(9·w·x^3+3·w·x^2+2·w·x+15·x+w)
(%o59)	(x-1)·x·(w·x^2+w·x+w+3)
(%o60)	(x-1)^2·x·(x+1)^2·(2·w·x^2+w+3)




### Bspline General Recursive formulas

 -->	/* Recursive function to define the B-spline basis functions with uniform knots */
	bspline_basis_old(i, p, t) := block(
	    [numer],
	    if p = 0 then (
	        if t >=i and t < i+1 then 1 else 0
	    )else (
	        numer : (t - i)/(p) * bspline_basis(i, p-1, t)       +  (i+p+1 - t)/(p) * bspline_basis(i+1, p-1, t),
	        if is(equal(numer, 0)) then 0 else numer
	    )
	);
(%o9)	bspline_basis(i,p,t):=block([numer],if p=0 then if t≥i ⋀ t<i+1 then 1 else 0 else 
(numer:(t-i)/p·bspline_basis(i,p-1,t)+(i+p+1-t)/p·bspline_basis(i+1,p-1,t),if is(equal(numer,0)) then 0 else numer))
 -->	/* Recursive function to define the B-spline basis functions with uniform knots */
	bspline_basis(i, p, t) := block(
	    [numer, denom1, denom2, term1, term2],
	    
	    /* Base case: degree 0 */
	    if p = 0 then (
	        if i <= t and t < i+1 then 1 else 0
	    )
	    else (
	        /* Recursive case: degree p */
	        
	        denom1 : p,  /* Denominators in recursive formula */
	        denom2 : p,
	        
	        /* Compute terms only if denominators are non-zero */
	        term1 : if denom1 # 0 then (t - i)/denom1 * bspline_basis(i, p-1, t) else 0,
	        term2 : if denom2 # 0 then (i+p+1 - t)/denom2 * bspline_basis(i+1, p-1, t) else 0,
	        
	        numer : term1 + term2,
	        
	        /* Return the computed value */
	        return(numer)
	    )
	);
(%o43)	bspline_basis(i,p,t):=block([numer,denom1,denom2,term1,term2],if p=0 then if i≤t ⋀ t<i+1 then 1 else 0 else (denom1:p,denom2:p,term1:if denom1≠0 then 
(t-i)/denom1·bspline_basis(i,p-1,t) else 0,term2:if denom2≠0 then (i+p+1-t)/denom2·bspline_basis(i+1,p-1,t) else 0,numer:term1+term2,return(numer)))
 -->	Bspl(i, p, t) := block( 
	    b1: ratsimp(  bspline_basis(i, p, t) ) , 
	    b2: subst(t+1, t, b1), 
	    ratsimp( b2 )
	);
(%o368)	Bspl(i,p,t):=block(b1:ratsimp(bspline_basis(i,p,t)),b2:subst(t+1,t,b1),ratsimp(b2))
 -->	Bspline(i, p, t) := block(
	    b1 : ratsimp(  bspline_basis(i, p, t) ),
	    b2: subst(t +i, t, b1),
	    ratsimp( b2 )
	);
(%o351)	Bspline(i,p,t):=block(b1:ratsimp(bspline_basis(i,p,t)),b2:subst(t+i,t,b1),ratsimp(b2))
O1: Linear B-spline
 -->	B1_1: Bspline( 0,1,t);
	B1_2: Bspline( 1,1,t); 
	plot2d( [B1_1,B1_2], [t, 0.0, 2.0] );
(%o482)	2-t

(%o483)	t

(%o484)	false
O2: Quadratic B-spline
 -->	b2_1: Bspl(  1,2,t) ;
	b2_2: Bspl(  0,2,t) ;
	b2_3: Bspl( -1,2,t) ;
	plot2d( [b2_1,b2_2,b2_3], [t, 0.0, 1.0],[y,0.,1.] );
(%o485)	t^2/2
rat: replaced 0.5 by 1/2 = 0.5

(%o486)	-((2·t^2-2·t-1)/2)
rat: replaced 0.5 by 1/2 = 0.5

(%o487)	(t^2-2·t+1)/2
(%o488)	false
 -->	B2_2: Bspline( 1,2,t);
	B2_1: Bspline( 0,2,t);
	B2_3: Bspline(-1,2,t); 
	plot2d( [B2_1,B2_2,B2_3], [t, 0.0, 3.0],[y,-1.,2.]  );
(%o418)	t^2/2
rat: replaced 0.5 by 1/2 = 0.5

(%o419)	-((2·t^2-6·t+3)/2)
rat: replaced 0.5 by 1/2 = 0.5

(%o420)	(t^2-6·t+9)/2
(%o421)	false
 -->	
(%o84)	false
O3: Cubic B-spline
 -->	b3_1: Bspl(  1,3,t) ;
	b3_2: Bspl(  0,3,t) ;
	b3_3: Bspl( -1,3,t) ;
	b3_4: Bspl( -2,3,t) ;
	plot2d( [b3_1,b3_2,b3_3,b3_4], [t, 0.0, 1.0],[y,-1.,2.] );
rat: replaced 0.1666666666666666 by 1/6 = 0.1666666666666666

(%o489)	t^3/6
rat: replaced 0.1666666666666666 by 1/6 = 0.1666666666666666

rat: replaced 0.5 by 1/2 = 0.5

(%o490)	-((3·t^3-3·t^2-3·t-1)/6)
rat: replaced 0.1666666666666666 by 1/6 = 0.1666666666666666

rat: replaced 0.3333333333333333 by 1/3 = 0.3333333333333333

rat: replaced 0.5 by 1/2 = 0.5

rat: replaced 0.5 by 1/2 = 0.5

(%o491)	(3·t^3-6·t^2+4)/6
rat: replaced 0.1666666666666666 by 1/6 = 0.1666666666666666

(%o492)	-((t^3-3·t^2+3·t-1)/6)
(%o493)	false
 -->	B3_1: Bspline(  1,3,t) ;
	B3_2: Bspline(  0,3,t) ;
	B3_3: Bspline( -1,3,t) ;
	B3_4: Bspline( -2,3,t) ; 
	plot2d( [B3_1,B3_2,B3_3,B3_4], [t, 0.0, 4.0],[y,-1.,2.] );
rat: replaced 0.1666666666666666 by 1/6 = 0.1666666666666666

(%o494)	t^3/6
rat: replaced 0.1666666666666666 by 1/6 = 0.1666666666666666

rat: replaced 0.5 by 1/2 = 0.5

(%o495)	-((3·t^3-12·t^2+12·t-4)/6)
rat: replaced 0.1666666666666666 by 1/6 = 0.1666666666666666

rat: replaced 0.3333333333333333 by 1/3 = 0.3333333333333333

rat: replaced 0.5 by 1/2 = 0.5

rat: replaced 0.5 by 1/2 = 0.5

(%o496)	(3·t^3-24·t^2+60·t-44)/6
rat: replaced 0.1666666666666666 by 1/6 = 0.1666666666666666

(%o497)	-((t^3-12·t^2+48·t-64)/6)
(%o498)	false
 -->	
(%o124)	false
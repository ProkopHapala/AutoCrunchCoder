# MolWorld_sp3_simple.h Class Dependencies
Analysis of class dependencies in the MolWorld_sp3_simple.h file.
## MolWorld_sp3_simple
### Method Dependencies:
#### MDloop
Calls:
- `MolWorld_sp3_simple::eval()`
- `MolWorld_sp3_simple::pullAtom()`
- `move_FIRE()`
- `sq()`

#### addDistConstrain
Calls:
- `push_back()`

#### buildMolecule_xyz
Calls:
- `MM::Builder::addAllEpairsByPi()`
- `MM::Builder::assignAllBondParams()`
- `MM::Builder::autoAllConfEPi()`
- `MM::Builder::chargeByNeighbors()`
- `MM::Builder::finishFragment()`
- `MM::Builder::setPiLoop()`
- `MM::checkNeighsRepeat()`
- `MolWorld_sp3_simple::loadGeom()`
- `MolWorld_sp3_simple::substituteMolecule()`
- `exit()`
- `printf()`

#### checkInvariants
Calls:
- `NBFF::torq()`
- `average()`
- `norm()`
- `sum()`

#### clear
Calls:
- `MolWorld_sp3_simple::clear()`
- `NBFF::dealloc()`
- `printf()`

#### eval
Calls:
- `MolWorld_sp3_simple::eval()`
- `NBFF::evalLJQs_ng4()`
- `NBFF::evalLJQs_ng4_PBC()`
- `VecN::set()`

#### init
Calls:
- `MM::Builder::addAllCapTopo()`
- `MM::Builder::randomizeAtomPos()`
- `MolWorld_sp3_simple::buildMolecule_xyz()`
- `MolWorld_sp3_simple::clear()`
- `MolWorld_sp3_simple::initParams()`
- `MolWorld_sp3_simple::insertSMILES()`
- `MolWorld_sp3_simple::makeFFs()`
- `printf()`
- `size()`

#### initNBmol
Calls:
- `MM::Builder::export_REQs()`
- `MM::print()`
- `MMFFparams::assignREs()`
- `NBFF::bindOrRealloc()`
- `printf()`
- `size()`

#### initParams
Calls:
- `MM::Builder::addCappingTypesByIz()`
- `MM::Builder::bindParams()`
- `MMFFparams::getAtomType()`
- `MMFFparams::printAngleTypes()`
- `MMFFparams::printBondTypes()`
- `MMFFparams::printDihedralTypes()`
- `MolWorld_sp3_simple::init()`

#### insertSMILES
Calls:
- `parseString()`

#### loadGeom
Calls:
- `MM::Builder::autoBonds()`
- `MM::Builder::autoBondsPBC()`
- `MM::Builder::cleanPis()`
- `MM::Builder::insertFlexibleMolecule()`
- `MM::Builder::loadMolType()`
- `MM::Builder::printAtomConfs()`
- `MM::Builder::printBonds()`
- `MM::Builder::tryAddConfsToAtoms()`
- `exit()`
- `file_exist()`
- `printf()`
- `readMatrix()`
- `size()`
- `sprintf()`

#### makeFFs
Calls:
- `MMFFsp3_loc::chargeToEpairs()`
- `MolWorld_sp3_simple::initNBmol()`
- `MolWorld_sp3_simple::makeMMFF()`
- `MolWorld_sp3_simple::relax_pi()`
- `MolWorld_sp3_simple::setOptimizer()`
- `_realloc()`

#### makeMMFF
Calls:
- `MM::Builder::assignAnglesMMFFsp3()`
- `MM::Builder::assignTorsions()`
- `MM::Builder::assignTypes()`
- `MM::Builder::checkBondsInNeighs()`
- `MM::Builder::checkBondsOrdered()`
- `MM::Builder::sortConfAtomsFirst()`
- `MM::Builder::toMMFFsp3_loc()`
- `MMFFsp3_loc::initPi()`
- `MMFFsp3_loc::makeNeighCells()`
- `MMFFsp3_loc::printTorsions()`
- `MMFFsp3_loc::setLvec()`
- `MolWorld_sp3_simple::makePBCshifts()`
- `exit()`
- `printf()`

#### printSwitches
Calls:
- `printf()`

#### pullAtom
Calls:
- `add()`
- `getForceSpringRay()`

#### relax_pi
Calls:
- `MMFFsp3_loc::assemble_atom()`
- `MMFFsp3_loc::cleanForce()`
- `MMFFsp3_loc::eval_atom()`
- `MMFFsp3_loc::move_atom_MD()`
- `MMFFsp3_loc::normalizePis()`
- `MolWorld_sp3_simple::toXYZ()`
- `fclose()`
- `fopen()`
- `printf()`

#### rotate_atoms
Calls:
- `normalized()`
- `rotate()`

#### run
Calls:
- `CollisionDamping::set()`
- `ForceField::move_MD()`
- `Kekule::move_GD()`
- `MolWorld_sp3_simple::eval()`
- `MolWorld_sp3_simple::saveXYZ()`
- `cleanVel()`
- `move_FIRE()`
- `move_FIRE_smooth()`
- `move_LeapFrog()`
- `printf()`
- `setTimeSteps()`
- `sprintf()`
- `sqrt()`

#### saveXYZ
Calls:
- `MolWorld_sp3_simple::saveXYZ()`

#### scanAngleToAxis_ax
Calls:
- `MolWorld_sp3_simple::eval()`
- `MolWorld_sp3_simple::toXYZ()`
- `add_mul()`
- `dot()`
- `fclose()`
- `fopen()`
- `fromAngle()`
- `mul()`
- `norm2()`
- `sprintf()`
- `sqrt()`

#### scanRotation
Calls:
- `MolWorld_sp3_simple::scanRotation_ax()`
- `normalized()`

#### scanRotation_ax
Calls:
- `MMFFsp3_loc::rotateNodes()`
- `MolWorld_sp3_simple::eval()`
- `MolWorld_sp3_simple::toXYZ()`
- `NBFF::torq()`
- `fclose()`
- `fopen()`
- `sprintf()`

#### scanTranslation
Calls:
- `MolWorld_sp3_simple::scanTranslation_ax()`
- `normalized()`

#### scanTranslation_ax
Calls:
- `MolWorld_sp3_simple::eval()`
- `MolWorld_sp3_simple::toXYZ()`
- `fclose()`
- `fopen()`
- `move()`
- `mul()`

#### selectRect
Calls:
- `MolWorld_sp3_simple::clear()`
- `_order()`
- `dot_to()`
- `isBetween()`
- `push_back()`

#### setOptimizer
Calls:
- `MolWorld_sp3_simple::setOptimizer()`

#### shift_atoms
Calls:
- `move()`
- `normalized()`

#### substituteMolecule
Calls:
- `MM::Builder::finishFragment()`
- `MM::Builder::sortConfAtomsFirst()`
- `MM::Builder::tryAddBondsToConfs()`
- `MM::Builder::tryAddConfsToAtoms()`
- `MolWorld_sp3_simple::substituteMolecule()`
- `Molecule::init_xyz()`
- `printf()`

#### toXYZ
Calls:
- `MMFFparams::writeXYZ()`
- `printf()`


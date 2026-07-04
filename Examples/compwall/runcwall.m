
close all
clear

%area = 0.1;   % set the size of the triangles in the mesh
areaRange = [0.2 0.1 0.05 0.025 0.0125];   % set the size of the triangles in the mesh

for j=1:length(areaRange)
  
area = areaRange(j);

runstr = ['triangle -pAqnea' num2str(area,'%10.8f') ' cwall.poly'];
fprintf('\nDOS Execute: %s\n\n',runstr);
[status] = dos(runstr, '-echo');

if status
  error('ERROR: Cannot generate the mesh with triangle.')
end

mesh = proctriangle('cwall.1');

neqns(j) = mesh.nn;

figure
plotmesh(mesh,'materials');
title(['Element  Area = ' num2str(area) ', Number of Equations = ' num2str(neqns(j))])
% shg
% pause

%==========================================================================

BC(1).label = 'Left Boundary';
BC(1).type  = 'temperature';
BC(1).data  = [ 100.0 ];
BC(1).ns    = [ 4 ];

BC(2).label = 'Right Boundary';
BC(2).type  = 'temperature';
BC(2).data  = [ 0.0 ];
BC(2).ns    = [ 2 ];

mathmodel.type = 'steady';

%  Each element block in the mesh must have a material name and integer
%  ID into the materials structure, defined:

mathmodel.ebmat(1).name  = 'A';  % element block material name
mathmodel.ebmat(1).matID = 1;    % material ID
mathmodel.ebmat(2).name  = 'B';
mathmodel.ebmat(2).matID = 2;
mathmodel.ebmat(3).name  = 'C';
mathmodel.ebmat(3).matID = 3;
mathmodel.ebmat(4).name  = 'D';
mathmodel.ebmat(4).matID = 4;

%  Define the material properties for each material

mat(1).name  = 'A';
mat(1).state = 1;
mat(1).ktype = 1;
mat(1).kdata = [ 1.0 ];

mat(2).name  = 'B';
mat(2).state = 1;
mat(2).ktype = 1;
mat(2).kdata = [ 1.0 ];

mat(3).name  = 'C';
mat(3).state = 1;
mat(3).ktype = 1;
mat(3).kdata = [ 2.0 ];

mat(4).name  = 'D';
mat(4).state = 1;
mat(4).ktype = 1;
mat(4).kdata = [ 1.0 ];

%==========================================================================

kBrange = [0.001 0.01 0.1 1.0 2.0 3.0 10.0 100.0 1000.0];  %  range of k_B values
%kBrange = [2.0 ];  %  range of k_B values

for i=1:length(kBrange)

  mat(2).name  = 'B';
  mat(2).state = 1;
  mat(2).ktype = 1;
  mat(2).kdata = kBrange(i);
  
  [nd, cvs] = chtuns(mesh, mathmodel, mat, BC);

%  Left and right boundary data profiles

  B.lndQ   = nd.Q(mesh.ns(4).ns);
  B.rndQ   = nd.Q(mesh.ns(2).ns);
  B.ly     = mesh.ndc(2,mesh.ns(4).ns)';
  B.ry     = mesh.ndc(2,mesh.ns(2).ns)';
  B.Qleft  = sum(B.lndQ);
  B.Qright = sum(B.rndQ);
  
  Qleft(i,j) = B.Qleft;

end

end

kBrange'
Qleft

figure
plot(kBrange,Qleft)
title('Variation in Heat Flow Rate, Q (W)')
xlabel('k_B (W/m-K)')
ylabel('Left Boundary Q (W)')
grid on

figure
%loglog(kBrange,Qleft)
semilogx(kBrange,Qleft)
title('Variation in Heat Flow Rate, Q (W)')
xlabel('k_B (W/m-K)')
ylabel('Left Boundary Q (W)')
grid on

%==========================================================================

figure
plotfcon(mesh, nd.T);
isov = 21;
%isov = linspace(0.8, 1.0, 11);  %  provide a list of isoline values
plotcont(mesh, nd.T, isov);
title('Temperature')

figure
plotmesh(mesh);
%plotcv(mesh);
scale = 2.0;
plotvec(cvs.loc, cvs.q, scale);
title('Heat Flux Vector at the CV Surface Midpoint')

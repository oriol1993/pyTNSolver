function [mT] = tnsfindvel(basefilename, epsrange)
%[mT] = tnsfindvel(basefilename, epsrange)
%
%  Description:
%
%    A modified version of TNSolver, which will solve a thermal model
%    by varying the emissivity for the surfrad conductors.
%
%    TNSolver is a thermal network solver.  The thermal model is described
%    in the input file.  See the user manual for a description of the input
%    file format.
%
%  Input:
%
%    basefilename = a character string of the base name of the input file
%                     'basefilename'.inp
%
%  Output:
%
%    mT() = node temperatures for each emissivity
%
%  Functions Called:
%
%    readinp = parse the input file
%    init    = initialize the model
%    driver  = solution driver
%
%  License:
%
%    Developed using Octave: http://www.gnu.org/software/octave/
%
%    This program is free software: you can redistribute it and/or modify
%    it under the terms of the GNU General Public License as published by
%    the Free Software Foundation, either version 3 of the License, or
%    (at your option) any later version.
%
%    This program is distributed in the hope that it will be useful,
%    but WITHOUT ANY WARRANTY; without even the implied warranty of
%    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
%    GNU General Public License for more details.
%
%    You should have received a copy of the GNU General Public License
%    along with this program.  If not, see <http://www.gnu.org/licenses/>.
%
%  Contact:
%
%    Bob Cochran
%    Applied CHT
%    rjc@heattransfer.org
%
%  History:
%
%    Who    Date   Version  Note
%    ---  -------- -------  -----------------------------------------------
%    RJC  09/30/14  0.1.0   Initial release.
%    RJC  10/28/14  0.2.0   All forms of a steady model are working.
%    RJC  02/15/15  0.3.0   Transient solver is now working.
%    RJC  10/13/15  0.4.0   Improved error handling, additional
%                           conductors and radiation enclosure
%
%==========================================================================

if nargin == 0
  error('TNSolver: You must supply the base name of the input file.\n')
elseif nargin > 3
  error('TNSolver: You have more than three input arguments.\n')
end  

%  Splash screen

fprintf('\n**********************************************************\n')
fprintf(  '*                                                        *\n')
fprintf(  '*          TNSolver - A Thermal Network Solver           *\n')
fprintf(  '*                                                        *\n')
fprintf(  '*         Modified Version for Least Squares Fit         *\n')
fprintf(  '*                of both h and emissivity                *\n')
fprintf(  '*                                                        *\n')
fprintf(  '*           %33s            *\n',verdate);
fprintf(  '*                                                        *\n')
fprintf(  '**********************************************************\n')

%  Open the input file

infile = [basefilename '.inp'];
fid = fopen(infile,'r');

if (fid < 0)
  error('TNSolver: Cannot open the input file: %s\n', infile)
end

%  Read the thermal model input file

fprintf('\nReading the input file: %s\n', which(infile))

[inperr, spar, nd, el, bc, src, ic, func, enc, mat] = readinp(fid, basefilename);

if inperr
  fprintf('\nErrors reading the input file.\nPlease correct them and try again.\n\n')
  T  = NaN;
  Q  = NaN;
  nd = NaN;
  el = NaN;
  return
end

global Toff       %  Set the input/output conversion for T
Toff = spar.Toff; %  T internally is always absolute temperature
global g          %  Gravity
g = spar.g;
global sigma
sigma = spar.sigma;

%  Initialize the thermal model

fprintf('\nInitializing the thermal network model ...\n')

[T, Q, spar, nd, el, bc, src, ic, func, enc, mat] = init(spar, nd, el, bc, src, ic, func, enc, mat);

%  Solve the thermal model

if spar.steady
  fprintf('\nStarting solution of a steady thermal network model ...\n')
else
  fprintf('\nStarting solution of a transient thermal network model ...\n')
end

%==========================================================================

%  Which conductors in the model are surfrad?

i = 0;
for e=1:length(el)
  if strcmpi(el(e).type, 'surfrad')
    i = i + 1;
    radel(i) = e;
  end
end  

if i == 0
  error('tnsfindemiss: The model does not have any surfrad conductors.')
end  

%  Determine the specimen temperature for each emissivity

for k=1:length(epsrange)

  for j=1:length(radel)
    el(radel(j)).emiss = epsrange(k);  %  set the current emissivity
    el(radel(j)).sF    = epsrange(k);  %  set the current emissivity
  end
  
  [T, Q, spar, nd, el, src, func] = tnsdriver(T, Q, spar, nd, el, bc, src, func, mat);

  mT(:,:,k) = T;  %  store the temperature solution

  T = T(1,2:3)' + spar.Toff;

  for n=1:length(nd)
    nd(n).T = T(n);   % set the initial temperatures to the last solution
  end  

end  

%==========================================================================

T = T - spar.Toff;

for n=1:length(nd)
  nd(n).T = T(n);
end  

outfile = [basefilename '.out'];
fid = fopen(outfile,'wt');
if (fid < 0)
  error('TNSolver: Cannot open the output file: %s\n', outfile)
end
writeout(fid, spar, nd, el, bc, src, ic, enc, mat);
fclose(fid);
fprintf('\nResults have been written to: %s\n',outfile)

outfile = [basefilename '_nd.csv'];
fid = fopen(outfile,'wt');
if (fid < 0)
  error('TNSolver: Cannot open the output file: %s\n', outfile)
end
wrtcsvnd(fid, spar, nd);
fclose(fid);
fprintf('\nNode results have been written to: %s\n',outfile)

outfile = [basefilename '_cond.csv'];
fid = fopen(outfile,'wt');
if (fid < 0)
  error('TNSolver: Cannot open the output file: %s\n', outfile)
end
wrtcsvel(fid, spar, nd, el);
fclose(fid);
fprintf('\nConductor results have been written to: %s\n',outfile)


fprintf('\nAll done ...\n\n')

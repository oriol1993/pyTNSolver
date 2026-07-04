function [beste] = ls_lumped_emiss(basefilename, exptime, expT, eps)
%[beste] = ls_lumped_emiss(basefilename, exptime, expT, eps)
%
%  Description:
%
%    Using TNSolver, find the best fit emissivity using a least-squares 
%    residual approach.
%
%  Inputs:
%
%    basefilename = TNSolver model input file
%    exptime()    = A vector of the time for each specimen TC temperature
%    expT()       = A vector of the specimen TC temperatures
%    eps()        = A vector of the range of emissivity to search
%                     eps = linspace(eps_lower,eps_upper,n)
%
%  Outputs:
%
%    beste = the best fit emissivity from the search range eps()
%
%==========================================================================

[mT] = tnsfindemiss(basefilename, eps);

%  No extrapolation of numerical solution - throw an error

err = 0;
if exptime(1) < mT(1,1,1)
  fprintf('ERROR - The first experimental time = %f, \n',exptime(1));
  fprintf('        is less than the first numerical time = %f.\n',mT(1,1,1));
  fprintf('        Please adjust the begin time in the TNSolver input file.\n');
  err = 1;
end  
if exptime(end) > mT(end,1,1)
  fprintf('ERROR - The last experimental time = %f, \n',exptime(end));
  fprintf('        is greater than the first numerical time = %f.\n',mT(end,1,1));
  fprintf('        Please adjust the end time in the TNSolver input file.\n');
  err = 1;
end  
if err == 1
  beste = NaN;
  return
end

%  Use interp1 to find the numerical solution at the time points in the
%  experimental data set.
%
%  interp1(x,y,xq,'linear')  - xq are the query points: exptime
%  interp1(x,y,xq,'pchip')   - xq are the query points: exptime

nTsolves = size(mT,3);
mTinterp = zeros(length(exptime),2,nTsolves);
for k=1:nTsolves
  mTinterp(:,1,k) = exptime;
%  mTinterp(:,2,k) = interp1(mT(:,1,k), mT(:,2,k), exptime, 'linear');
  mTinterp(:,2,k) = interp1(mT(:,1,k), mT(:,2,k), exptime, 'pchip');
end

%  Residuals

r = zeros(length(eps),1);

for k=1:length(eps)
  for i=1:length(expT)
    r(k) = r(k) + (expT(i) - mTinterp(i,2,k))^2;
  end
end

[rmin, n] = min(r);
beste = eps(n);

figure
plot(eps,r)
ylabel('residual')
xlabel('emissivity')
title(['Best Fit \epsilon = ' num2str(beste) ])
shg

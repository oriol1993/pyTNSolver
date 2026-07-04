function [besth] = ls_lumped_h(basefilename, exptime, expT, h)
%[besth] = ls_lumped_vel(basefilename, exptime, expT, h)
%
%  Description:
%
%    Using TNSolver, find the best fit convection heat transfer 
%    coefficient, h, using a least-squares residual approach.
%
%  Inputs:
%
%    basefilename = TNSolver model input file
%    exptime()    = A vector of the time for each specimen TC temperature
%    expT()       = A vector of the specimen TC temperatures
%    h()          = A vector of the range of h to search
%                     h = linspace(h_lower,h_upper,n)
%
%  Outputs:
%
%    besth = the best fit coefficient from the search range h()
%
%==========================================================================

[mT] = tnsfindh(basefilename, h);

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

r = zeros(length(h),1);

for k=1:length(h)
  for i=1:length(expT)
    r(k) = r(k) + (expT(i) - mTinterp(i,2,k))^2;
  end
end

[rmin, n] = min(r);
besth = h(n);

figure
plot(h,r)
ylabel('residual')
xlabel('heat transfer coefficient, h')
title(['Best Fit h = ' num2str(besth) ])
shg


function [T, Bi] = lumpedmass(time, rho, c, V, h, A, Ti, Tinf, k)
%[T, Bi] = lumpedmass(time, rho, c, V, h, A, Ti, Tinf, k)
%
%  Description:
%
%    Analytical solution for lumped capacitance method solution of 
%    transient cooling/heating of an object.
%
%  Inputs:
%
%    time() - a vector of time at which temperature is desired
%               time = linspace(begin_time, end_time, number_times);
%    rho    - density of object
%    c      - specific heat of object
%    V      - volume of object
%    h      - convection heat transfer coefficient from object to fluid
%    A      - surface area of object
%    Ti     - initial temperature of object
%    Tinf   - fluid temperature
%    k      - thermal conductivity of object
%
%  Outputs:
%
%    T() - a vector of temperatures at requested times
%    Bi  - Biot number, should be less than 0.1 for lumped capacitance
%
%==========================================================================

Lc = V/A;     %  characteristic length
Bi = h*Lc/k;  %  Biot number

if Bi > 0.1
  fprintf('WARNING - Biot number = %g, is greater than 0.1',Bi);
end  

for i=1:length(time)
  Fo   = k*time(i)/(rho*c*Lc^2);  %  Fourier number
  T(i) = (Ti - Tinf)*exp(-Bi*Fo) + Tinf;
end

end
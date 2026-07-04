
%  Run all the cases for each composite wall model

[T, Q, nd, el]= tnsolver('cwall1a');  % k_B = 0.001
Qleft(1) = Q(1);
[T, Q, nd, el]= tnsolver('cwall1b');  % k_B = 0.01
Qleft(2) = Q(1);
[T, Q, nd, el]= tnsolver('cwall1c');  % k_B = 0.1
Qleft(3) = Q(1);
[T, Q, nd, el]= tnsolver('cwall1d');  % k_B = 1.0
Qleft(4) = Q(1);
[T, Q, nd, el]= tnsolver('cwall1e');  % k_B = 2.0
Qleft(5) = Q(1);
[T, Q, nd, el]= tnsolver('cwall1f');  % k_B = 3.0
Qleft(6) = Q(1);
[T, Q, nd, el]= tnsolver('cwall1g');  % k_B = 10.0
Qleft(7) = Q(1);
[T, Q, nd, el]= tnsolver('cwall1h');  % k_B = 100.0
Qleft(8) = Q(1);
[T, Q, nd, el]= tnsolver('cwall1i');  % k_B = 1000.0
Qleft(9) = Q(1);

Qleft'

[T, Q, nd, el]= tnsolver('cwall2a');  % k_B = 0.001
Qleft(1) = Q(1) + Q(4);
[T, Q, nd, el]= tnsolver('cwall2b');  % k_B = 0.01
Qleft(2) = Q(1) + Q(4);
[T, Q, nd, el]= tnsolver('cwall2c');  % k_B = 0.1
Qleft(3) = Q(1) + Q(4);
[T, Q, nd, el]= tnsolver('cwall2d');  % k_B = 1.0
Qleft(4) = Q(1) + Q(4);
[T, Q, nd, el]= tnsolver('cwall2e');  % k_B = 2.0
Qleft(5) = Q(1) + Q(4);
[T, Q, nd, el]= tnsolver('cwall2f');  % k_B = 3.0
Qleft(6) = Q(1) + Q(4);
[T, Q, nd, el]= tnsolver('cwall2g');  % k_B = 10.0
Qleft(7) = Q(1) + Q(4);
[T, Q, nd, el]= tnsolver('cwall2h');  % k_B = 100.0
Qleft(8) = Q(1) + Q(4);
[T, Q, nd, el]= tnsolver('cwall2i');  % k_B = 1000.0
Qleft(9) = Q(1) + Q(4);

Qleft'
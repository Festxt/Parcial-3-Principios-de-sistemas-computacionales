//{0^n1^n|n>=0}
//Mark a 0 with X, the matching 1 with Y, rewind to the last X.
start:q1
accept:t
reject:r
q1 0->q2 X R //mark a 0
q1 Y->q4 Y R //no 0 left: only Y's may remain
q1 _->t _ R //empty input
q2 0->q2 0 R //look for a 1
q2 Y->q2 Y R
q2 1->q3 Y L //mark it
q3 0->q3 0 L //rewind to the last X
q3 Y->q3 Y L
q3 X->q1 X R
q4 Y->q4 Y R
q4 _->t _ R
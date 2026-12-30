#include <initializer_list>
#include <cstdint>
#include <cassert>
#include <cstdlib>
#include <cstdio>
static int8_t temp_diff=0;
static int step(int8_t input) {
  const int8_t delta = input;
  if ((temp_diff > 0 && delta < 0) || (temp_diff < 0 && delta > 0))
    temp_diff = 0;
  temp_diff += delta;


    if (std::abs(temp_diff)<4) return 0;
    int sign=temp_diff>0?1:-1;
    temp_diff=0;
    return sign;
}
int main() {
    for(int dir: {-1,1}) {
        for(int residual=0; residual<=3; residual++) {
            temp_diff=0;
            for(int j=0;j<3;j++) assert(step(dir)==0);
            assert(step(dir)==dir);
            for(int j=0;j<residual;j++) assert(step(dir)==0);
            for(int j=0;j<3;j++) assert(step(-dir)==0);
            assert(step(-dir)==-dir);
        }
        temp_diff=0;
        for(int j=0;j<5;j++) {
            for(int i=0;i<3;i++) assert(step(dir)==0);
            assert(step(dir)==dir);
        }
        temp_diff=0;
        for(int j=0;j<50;j++) { assert(step(dir)==0); assert(step(-dir)==0); assert(step(0)==0); }
        temp_diff=0;
        assert(step(2*dir)==0); assert(step(2*dir)==dir);
        assert(step(dir)==0); assert(step(-2*dir)==0); assert(step(-2*dir)==-dir);
    }
    std::puts("PASS: C++ extracted source pulse tests, both directions, residuals 0-3, idle, alternating and repeated steps");
}

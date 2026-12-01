#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <inttypes.h>
#define MASK UINT64_MAX
#define FNV_OFFSET UINT32_C(2166136261)
#define FNV_PRIME UINT32_C(16777619)
#define N 30000

static uint64_t ack(int m, int n) {
  if (m == 0) return (uint64_t)n + 1;
  if (n == 0) return ack(m - 1, 1);
  return ack(m - 1, (int)ack(m, n - 1));
}
static uint64_t collatz(void) {
  uint64_t bn=0, bl=0;
  for (uint64_t start=1; start<=20000; start++) {
    uint64_t n=start, len=1;
    while (n != 1) { n = n%2==0 ? n/2 : 3*n+1; len++; }
    if (len > bl) { bn=start; bl=len; }
  }
  return bn*1000+bl;
}
static uint64_t tak(int x,int y,int z) {
  if (y >= x) return (uint64_t)z;
  return tak(tak(x-1,y,z), tak(y-1,z,x), tak(z-1,x,y));
}
static uint64_t hofq(void) {
  const int n=20000; uint64_t *q=(uint64_t*)calloc((size_t)n+1,sizeof(uint64_t));
  q[1]=q[2]=1;
  for (int i=3;i<=n;i++) q[i]=q[i-(int)q[i-1]]+q[i-(int)q[i-2]];
  uint64_t s=0; for(int i=n-99;i<=n;i++) s+=q[i];
  uint64_t out=q[n]*1000000+s; free(q); return out;
}
static uint32_t fnv(const unsigned char *p,size_t n) {
  uint32_t h=FNV_OFFSET; for(size_t i=0;i<n;i++) h=(h^p[i])*FNV_PRIME; return h;
}
static uint64_t brainfuck(const char *path,int want_quine) {
  FILE *f=fopen(path,"rb"); if(!f) return 0;
  fseek(f,0,SEEK_END); long len=ftell(f); rewind(f);
  unsigned char *src=(unsigned char*)malloc((size_t)len+1); len=(long)fread(src,1,(size_t)len,f); fclose(f);
  unsigned char *code=(unsigned char*)malloc((size_t)len+1); int *jump=(int*)calloc((size_t)len+1,sizeof(int)); int n=0, top=0; int *stack=(int*)malloc(((size_t)len+1)*sizeof(int));
  for(long i=0;i<len;i++) if(strchr("><+-.,[]",src[i])) code[n++]=src[i];
  for(int i=0;i<n;i++) { if(code[i]=='[') stack[top++]=i; else if(code[i]==']') { int j=stack[--top]; jump[i]=j; jump[j]=i; } }
  unsigned char *tape=(unsigned char*)calloc(30000,1), *out=(unsigned char*)malloc(100000);
  size_t outn=0; int ptr=0,ip=0;
  while(ip<n) {
    switch(code[ip]) {
      case '>': if(++ptr>=30000) ptr=0; break;
      case '<': if(--ptr<0) ptr=29999; break;
      case '+': tape[ptr]++; break;
      case '-': tape[ptr]--; break;
      case '.': if(outn<100000) out[outn++]=tape[ptr]; break;
      case ',': tape[ptr]=0; break;
      case '[': if(!tape[ptr]) ip=jump[ip]; break;
      case ']': if(tape[ptr]) ip=jump[ip]; break;
    }
    ip++;
  }
  uint64_t result=(uint64_t)(fnv(out,outn)^(uint32_t)outn);
  if(want_quine) result=(outn==(size_t)n && memcmp(out,code,outn)==0) ? result : UINT64_MAX;
  free(src);free(code);free(jump);free(stack);free(tape);free(out);return result;
}
static uint64_t life(void) {
  const int w=64,h=64; unsigned char a[4096],b[4096]; uint64_t seed=0xC0FFEE;
  for(int i=0;i<w*h;i++){seed=(seed*UINT64_C(1103515245)+12345)%UINT64_C(2147483648);a[i]=(unsigned char)((seed/65536)%2);}
  for(int g=0;g<64;g++) for(int y=0;y<h;y++) for(int x=0;x<w;x++) {
    int xm=(x+w-1)%w,xp=(x+1)%w,ym=(y+h-1)%h,yp=(y+1)%h,i=y*w+x;
    int nb=a[ym*w+xm]+a[ym*w+x]+a[ym*w+xp]+a[y*w+xm]+a[y*w+xp]+a[yp*w+xm]+a[yp*w+x]+a[yp*w+xp];
    b[i]=(unsigned char)(nb==3 || (a[i] && nb==2));
    if(x==w-1 && y==h-1) memcpy(a,b,sizeof(a));
  }
  uint64_t sum=0; for(int i=0;i<w*h;i++) sum+=(uint64_t)(i+1)*a[i]; return sum;
}
static uint64_t ant(void) {
  const int w=256,h=256; unsigned char *cells=(unsigned char*)calloc((size_t)w*h,1);
  int x=w/2,y=h/2,d=0;
  for(int i=0;i<50000;i++) { int at=y*w+x; if(!cells[at]) {d=(d+1)&3;cells[at]=1;} else {d=(d+3)&3;cells[at]=0;}
    if(d==0)y=(y+h-1)%h;else if(d==1)x=(x+1)%w;else if(d==2)y=(y+1)%h;else x=(x+w-1)%w; }
  uint64_t count=0;for(int i=0;i<w*h;i++)count+=cells[i];free(cells);return count*100000+(uint64_t)y*w+x;
}
static uint64_t leibniz(void) {
  double s=0;for(int i=0;i<500000;i++)s+=(i%2==0?1.0:-1.0)/(2.0*i+1.0);return (uint64_t)(4.0*s*1000000000.0);
}
static uint64_t forth(void) {
  static const unsigned char program[]={0,1,2,3,4,5};
  uint64_t sum=0;
  for(int repeat=0;repeat<20000;repeat++) {
    int stack[4],top=0;
    for(size_t pc=0;pc<sizeof(program);pc++) switch(program[pc]) {
      case 0: stack[top++]=3; break;
      case 1: stack[top++]=4; break;
      case 2: { int rhs=stack[--top],lhs=stack[--top]; stack[top++]=lhs+rhs; break; }
      case 3: stack[top]=stack[top-1]; top++; break;
      case 4: { int rhs=stack[--top],lhs=stack[--top]; stack[top++]=lhs*rhs; break; }
      case 5: sum+=(uint64_t)stack[--top]; break;
    }
  }
  return sum;
}
typedef struct Tiny { uint64_t a,b; } Tiny;
static uint64_t allocstorm(void) {
  uint64_t sum=0; for(uint64_t base=0;base<2000000;base+=10000){Tiny *xs[10000];for(uint64_t i=0;i<10000;i++){xs[i]=(Tiny*)malloc(sizeof(Tiny));xs[i]->a=base+i;xs[i]->b=xs[i]->a+21930;}
    for(int i=0;i<10000;i++){sum+=xs[i]->a+xs[i]->b;free(xs[i]);}}return sum;
}
typedef struct Node { uint64_t v; struct Node *next; } Node;
static uint64_t linked(void) {
  Node *head=NULL;for(uint64_t i=0;i<100000;i++){Node *p=(Node*)malloc(sizeof(Node));p->v=i;p->next=head;head=p;}
  uint64_t sum=0;while(head){Node *p=head;head=head->next;sum+=p->v*131;free(p);}return sum;
}
static uint64_t branch(void) {
  uint64_t x=0x12345678;int64_t total=0;for(int i=0;i<500000;i++){x=(x*UINT64_C(1103515245)+12345)%UINT64_C(2147483648);if((x/65536)%2)total+=i;else total-=i;}return (uint64_t)total&UINT64_C(0x7FFFFFFF);
}
static uint64_t overflow(void) {
  uint64_t x=UINT64_C(4294967281);for(int i=0;i<1000000;i++)x=(x*UINT64_C(1664525)+UINT64_C(1013904223))%UINT64_C(4294967296);return x%UINT64_C(2147483648);
}
static uint64_t dispatch_one(uint64_t x) { switch(x) {
#include "switch.inc"
    default:return 0; } }
static uint64_t dispatch(void) {
  uint64_t x=UINT64_C(0x9E3779B9),sum=0;for(int i=0;i<200000;i++){x=(x*UINT64_C(1664525)+UINT64_C(1013904223))%UINT64_C(4294967296);sum+=dispatch_one((x/4194304)%1024);}return sum;
}
__attribute__((noinline)) static uint64_t tail(uint64_t n,uint64_t acc) { if(!n)return acc;return tail(n-1,acc+1); }
static uint64_t run(const char *name,const char *fixtures) {
  char path[4096];
  if(!strcmp(name,"ackermann")){uint64_t s=0;for(int i=0;i<100;i++)s+=ack(3,8);return s;}
  if(!strcmp(name,"collatz"))return collatz();
  if(!strcmp(name,"tak")){uint64_t s=0;for(int i=0;i<100;i++)s+=tak(12,6,0);return s;}
  if(!strcmp(name,"hofstadter_q"))return hofq();
  if(!strcmp(name,"brainfuck_mandel")){snprintf(path,sizeof(path),"%s/mandel.b",fixtures);return brainfuck(path,0);}
  if(!strcmp(name,"game_of_life"))return life();
  if(!strcmp(name,"langtons_ant"))return ant();
  if(!strcmp(name,"leibniz_pi"))return leibniz();
  if(!strcmp(name,"forth_interpreter"))return forth();
  if(!strcmp(name,"allocation_storm"))return allocstorm();
  if(!strcmp(name,"linked_list_churn"))return linked();
  if(!strcmp(name,"branch_torture"))return branch();
  if(!strcmp(name,"integer_overflow"))return overflow();
  if(!strcmp(name,"quine_self_print")){snprintf(path,sizeof(path),"%s/quine505.b",fixtures);return brainfuck(path,1);}
  if(!strcmp(name,"huge_dispatch"))return dispatch();
  if(!strcmp(name,"tail_call_loop"))return tail(6000,0);
  return 0;
}
int main(int argc,char **argv) {
  if(argc<2){fprintf(stderr,"usage: quirky BENCH [FIXTURE_DIR]\n");return 2;}
  const char *fixtures=argc>2?argv[2]:"benchmarks/quirky/fixtures";
  printf("checksum=%" PRIu64 "\n",run(argv[1],fixtures));return 0;
}

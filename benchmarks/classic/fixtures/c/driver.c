#define _POSIX_C_SOURCE 200809L
#include <inttypes.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef uint64_t u64;

static u64 fib(int n) { return n < 2 ? (u64)n : fib(n - 1) + fib(n - 2); }

static u64 nbody(int steps) {
    double p[3][3] = {{-1,0,0},{1,0,0},{0,0,0}}, v[3][3] = {{0,-.15,0},{0,.15,0},{0,0,0}};
    double m[3] = {1,1,1};
    for (int s=0;s<steps;s++) {
        for (int i=0;i<3;i++) for (int j=i+1;j<3;j++) {
            double d[3], d2=0;
            for (int k=0;k<3;k++) { d[k]=p[j][k]-p[i][k]; d2+=d[k]*d[k]; }
            double scale=.001/(d2*sqrt(d2));
            for (int k=0;k<3;k++) { v[i][k]+=d[k]*scale*m[j]; v[j][k]-=d[k]*scale*m[i]; }
        }
        for (int i=0;i<3;i++) for (int k=0;k<3;k++) p[i][k]+=v[i][k];
    }
    double e=0;
    for (int i=0;i<3;i++) {
        for (int k=0;k<3;k++) e+=.5*m[i]*v[i][k]*v[i][k];
        for (int j=i+1;j<3;j++) {
            double d2=0; for (int k=0;k<3;k++) { double d=p[j][k]-p[i][k]; d2+=d*d; }
            e-=m[i]*m[j]/sqrt(d2);
        }
    }
    return (u64)llround(e*1000000000.0);
}

static double mat_a(int i,int j) { int q=i+j; return 1.0/(q*(q+1)/2+i+1); }
static u64 spectral(int n) {
    double *u=(double*)malloc((size_t)n*sizeof(double)), *v=(double*)malloc((size_t)n*sizeof(double));
    for(int i=0;i<n;i++) u[i]=1;
    for(int iter=0;iter<10;iter++) {
        for(int i=0;i<n;i++){ double s=0; for(int j=0;j<n;j++) s+=mat_a(i,j)*u[j]; v[i]=s; }
        for(int i=0;i<n;i++){ double s=0; for(int j=0;j<n;j++) s+=mat_a(j,i)*v[j]; u[i]=s; }
    }
    double vv=0,uu=0; for(int i=0;i<n;i++){ vv+=v[i]*v[i]; uu+=u[i]*u[i]; }
    free(u); free(v); return (u64)llround(sqrt(vv/uu)*1000000000000.0);
}

static u64 mandelbrot(int n) {
    u64 inside=0;
    for(int y=0;y<n;y++){ double ci=2.0*y/n-1.0;
        for(int x=0;x<n;x++){ double cr=2.5*x/n-2.0,zr=0,zi=0; int it=0;
            while(zr*zr+zi*zi<=4.0&&it<50){ double nr=zr*zr-zi*zi+cr,ni=2*zr*zi+ci; zr=nr;zi=ni;it++; }
            inside+=(it==50);
        }
    } return inside;
}

typedef struct Tree { struct Tree *left, *right; } Tree;
static Tree *tree_make(int d) { if(d==0)return NULL;Tree*t=(Tree*)malloc(sizeof(Tree));t->left=tree_make(d-1);t->right=tree_make(d-1);return t; }
static u64 tree_check(Tree*t) { return t==NULL?1:1+tree_check(t->left)+tree_check(t->right); }
static void tree_free(Tree*t) { if(t){tree_free(t->left);tree_free(t->right);free(t);} }
static u64 binary_trees(int depth) {
    u64 total=0; for(int d=4;d<=depth;d+=2){ u64 reps=1ULL<<(depth-d+4); for(u64 i=0;i<reps;i++){Tree*t=tree_make(d);total+=tree_check(t);tree_free(t);} } return total;
}

static void reverse_ints(int *a,int n){ for(int i=0,j=n-1;i<j;i++,j--){int t=a[i];a[i]=a[j];a[j]=t;} }
static u64 fannkuch(int n){
    int *p=(int*)malloc((size_t)n*sizeof(int)),*q=(int*)malloc((size_t)n*sizeof(int)),*cnt=(int*)calloc((size_t)n,sizeof(int));
    for(int i=0;i<n;i++)p[i]=i; int sign=1,maxf=0,r=n; int64_t sum=0;
    for(;;){
        while(r!=1){cnt[r-1]=r;r--;}
        if(p[0]!=0){memcpy(q,p,(size_t)n*sizeof(int));int f=0;while(q[0]!=0){int k=q[0];reverse_ints(q,k+1);f++;}if(f>maxf)maxf=f;sum+=(int64_t)sign*f;}
        for(;;){if(r==n){free(p);free(q);free(cnt);return ((u64)maxf<<32)^(u64)sum;}int first=p[0];for(int i=0;i<r;i++)p[i]=p[i+1];p[r]=first;cnt[r]--;if(cnt[r]>0)break;r++;}
        sign=-sign;
    }
}

static u64 fasta(int n){ static const unsigned char a[]="ACGT"; u64 s=1,h=1469598103934665603ULL;
    for(int i=0;i<n;i++){s=(s*48271)%2147483647;h=(h^a[s&3])*1099511628211ULL;}return h;
}
static u64 knucleotide(int n){
    enum{SZ=4096}; uint32_t keys[SZ]={0},vals[SZ]={0},used[SZ]={0}; uint32_t code=0;u64 s=1,sum=0;const uint32_t mask=1023;
    for(int i=0;i<n;i++){s=(s*48271)%2147483647;code=((code<<2)|(s&3))&mask;if(i>=4){uint32_t slot=(code*2654435761u)&(SZ-1);while(used[slot]&&keys[slot]!=code)slot=(slot+1)&(SZ-1);used[slot]=1;keys[slot]=code;vals[slot]++;}}
    for(int i=0;i<SZ;i++)if(used[i])sum+=(u64)(keys[i]+1)*vals[i];return sum;
}

static u64 matmul(int n){
    double *a=(double*)malloc((size_t)n*n*sizeof(double)),*b=(double*)malloc((size_t)n*n*sizeof(double));
    for(int i=0;i<n;i++)for(int k=0;k<n;k++)a[i*n+k]=(i*17+k*13)%101/101.0;
    for(int k=0;k<n;k++)for(int j=0;j<n;j++)b[k*n+j]=(k*7+j*19)%103/103.0;
    double total=0;for(int i=0;i<n;i++)for(int j=0;j<n;j++){double s=0;for(int k=0;k<n;k++)s+=a[i*n+k]*b[k*n+j];total+=s*(1+(i*n+j)%17);}
    free(a);free(b);return (u64)llround(total*1000000.0);
}

static u64 sieve(int n){unsigned char *p=(unsigned char*)malloc((size_t)n+1);memset(p,1,(size_t)n+1);p[0]=p[1]=0;
    for(int i=2;(int64_t)i*i<=n;i++)if(p[i])for(int j=i*i;j<=n;j+=i)p[j]=0;
    u64 count=0,sum=0;for(int i=2;i<=n;i++)if(p[i]){count++;sum+=(u64)i;}free(p);return(count<<32)|sum;
}
static int *values(int n){int *a=(int*)malloc((size_t)n*sizeof(int));uint64_t s=1;for(int i=0;i<n;i++){s=(s*48271)%2147483647;a[i]=(int)s;}return a;}
static int cmp_int(const void*a,const void*b){int x=*(const int*)a,y=*(const int*)b;return(x>y)-(x<y);}
static u64 sort_checksum(int *a,int n){u64 sum=0;for(int i=0;i<n;i++){if(i&&a[i-1]>a[i]){fprintf(stderr,"sort verification failed\n");exit(3);}sum+=(u64)a[i];}return(sum<<32)^((u64)a[0]^(u64)a[n-1]);}
static u64 quicksort(int n){int*a=values(n);qsort(a,(size_t)n,sizeof(int),cmp_int);u64 x=sort_checksum(a,n);free(a);return x;}
static void merge(int*a,int*t,int lo,int mid,int hi){int i=lo,j=mid,k=lo;while(i<mid&&j<hi)t[k++]=a[i]<=a[j]?a[i++]:a[j++];while(i<mid)t[k++]=a[i++];while(j<hi)t[k++]=a[j++];}
static u64 mergesort(int n){int*a=values(n),*t=(int*)malloc((size_t)n*sizeof(int));for(int w=1;w<n;w*=2){for(int lo=0;lo<n;lo+=2*w){int m=lo+w<n?lo+w:n,h=lo+2*w<n?lo+2*w:n;merge(a,t,lo,m,h);}int*x=a;a=t;t=x;}u64 x=sort_checksum(a,n);free(a);free(t);return x;}

static u64 string_build(int n){unsigned char *s=(unsigned char*)malloc((size_t)n);u64 h=1469598103934665603ULL;for(int i=0;i<n;i++)s[i]=(unsigned char)(32+(i*17+11)%95);for(int i=0;i<n;i++)h=(h^s[i])*1099511628211ULL;free(s);return h;}
static u64 json_parse(int n){const char *text="{\"id\":12345,\"score\":678,\"active\":true,\"name\":\"rey\"}";u64 total=0;for(int i=0;i<n;i++){const char*p=strstr(text,"\"id\":");u64 one=(u64)strtol(p+5,NULL,10);p=strstr(text,"\"score\":");one+=(u64)strtol(p+8,NULL,10);one+=1;one+=3;total+=one;}return total;}

static void emit(const char*name,u64 checksum,int processed){printf("checksum=%" PRIu64 " processed=%d\n",checksum,processed);(void)name;}
int main(int argc,char**argv){if(argc!=2)return 2;const char*b=argv[1];
    if(!strcmp(b,"fib-recursive"))emit(b,fib(35),35);
    else if(!strcmp(b,"n-body"))emit(b,nbody(1000),1000);
    else if(!strcmp(b,"spectral-norm"))emit(b,spectral(100),100);
    else if(!strcmp(b,"mandelbrot"))emit(b,mandelbrot(250),250);
    else if(!strcmp(b,"binary-trees"))emit(b,binary_trees(15),15);
    else if(!strcmp(b,"fannkuch-redux"))emit(b,fannkuch(8),8);
    else if(!strcmp(b,"fasta"))emit(b,fasta(200000),200000);
    else if(!strcmp(b,"k-nucleotide"))emit(b,knucleotide(200000),200000);
    else if(!strcmp(b,"float-matmul"))emit(b,matmul(96),96);
    else if(!strcmp(b,"sieve"))emit(b,sieve(2000000),2000000);
    else if(!strcmp(b,"quicksort-10m"))emit(b,quicksort(10000000),10000000);
    else if(!strcmp(b,"mergesort-10m"))emit(b,mergesort(10000000),10000000);
    else if(!strcmp(b,"string-building"))emit(b,string_build(500000),500000);
    else if(!strcmp(b,"json-ish-parse"))emit(b,json_parse(100000),100000);
    else return 2; return 0;
}

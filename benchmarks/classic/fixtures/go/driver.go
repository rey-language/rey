package main

import (
	"encoding/json"
	"fmt"
	"math"
	"os"
	"sort"
)

func fib(n int) uint64 { if n < 2 { return uint64(n) }; return fib(n-1)+fib(n-2) }
func nbody(steps int) uint64 {
	p := [3][3]float64{{-1,0,0},{1,0,0},{0,0,0}}; v := [3][3]float64{{0,-.15,0},{0,.15,0},{0,0,0}}; m := [3]float64{1,1,1}
	for s:=0;s<steps;s++ { for i:=0;i<3;i++ { for j:=i+1;j<3;j++ { d:=[3]float64{}; d2:=0.0; for k:=0;k<3;k++ { d[k]=p[j][k]-p[i][k]; d2+=d[k]*d[k] }; scale:=.001/(d2*math.Sqrt(d2)); for k:=0;k<3;k++ { v[i][k]+=d[k]*scale*m[j]; v[j][k]-=d[k]*scale*m[i] } } }; for i:=0;i<3;i++ { for k:=0;k<3;k++ { p[i][k]+=v[i][k] } } }
	e:=0.0; for i:=0;i<3;i++ { for k:=0;k<3;k++ { e+=.5*m[i]*v[i][k]*v[i][k] }; for j:=i+1;j<3;j++ { d2:=0.0;for k:=0;k<3;k++{d:=p[j][k]-p[i][k];d2+=d*d};e-=m[i]*m[j]/math.Sqrt(d2) } }; return uint64(int64(math.Round(e*1e9)))
}
func spectral(n int) uint64 { a:=func(i,j int)float64{q:=i+j;return 1/float64(q*(q+1)/2+i+1)};u:=make([]float64,n);v:=make([]float64,n);for i:=range u{u[i]=1};for z:=0;z<10;z++{for i:=0;i<n;i++{s:=0.0;for j:=0;j<n;j++{s+=a(i,j)*u[j]};v[i]=s};for i:=0;i<n;i++{s:=0.0;for j:=0;j<n;j++{s+=a(j,i)*v[j]};u[i]=s}};vv,uu:=0.0,0.0;for i:=0;i<n;i++{vv+=v[i]*v[i];uu+=u[i]*u[i]};return uint64(math.Round(math.Sqrt(vv/uu)*1e12)) }
func mandelbrot(n int) uint64 { inside:=uint64(0);for y:=0;y<n;y++{ci:=2*float64(y)/float64(n)-1;for x:=0;x<n;x++{cr:=2.5*float64(x)/float64(n)-2;zr,zi:=0.0,0.0;it:=0;for zr*zr+zi*zi<=4&&it<50{nr:=zr*zr-zi*zi+cr;ni:=2*zr*zi+ci;zr,zi=nr,ni;it++};if it==50{inside++}}};return inside }
type Tree struct{left,right *Tree}
func treeMake(d int)*Tree{if d==0{return nil};return &Tree{treeMake(d-1),treeMake(d-1)}}
func treeCheck(t *Tree)uint64{if t==nil{return 1};return 1+treeCheck(t.left)+treeCheck(t.right)}
func binaryTrees(depth int)uint64{var total uint64;for d:=4;d<=depth;d+=2{reps:=1<<(depth-d+4);for i:=0;i<reps;i++{t:=treeMake(d);total+=treeCheck(t)}};return total}
func reverse(a []int){for i,j:=0,len(a)-1;i<j;i,j=i+1,j-1{a[i],a[j]=a[j],a[i]}}
func nextPerm(p []int)bool{i:=len(p)-2;for i>=0&&p[i]>=p[i+1]{i--};if i<0{return false};j:=len(p)-1;for p[j]<=p[i]{j--};p[i],p[j]=p[j],p[i];for a,b:=i+1,len(p)-1;a<b;a,b=a+1,b-1{p[a],p[b]=p[b],p[a]};return true}
func fannkuch(n int) uint64 { p:=make([]int,n);q:=make([]int,n);count:=make([]int,n);for i:=range p{p[i]=i};sum,sign,maxf,r:=int64(0),int64(1),0,n;for{for r!=1{count[r-1]=r;r--};if p[0]!=0{copy(q,p);f:=0;for q[0]!=0{k:=q[0];reverse(q[:k+1]);f++};if f>maxf{maxf=f};sum+=sign*int64(f)};for{if r==n{return uint64(maxf)<<32^uint64(sum)};first:=p[0];for i:=0;i<r;i++{p[i]=p[i+1]};p[r]=first;count[r]--;if count[r]>0{break};r++};sign=-sign} }
func fasta(n int) uint64 { a:=[]byte("ACGT");s:=uint64(1);h:=uint64(1469598103934665603);for i:=0;i<n;i++{s=s*48271%2147483647;h=(h^uint64(a[s&3]))*1099511628211};return h }
func knucleotide(n int) uint64 { m:=map[uint32]uint64{};s:=uint64(1);code:=uint32(0);for i:=0;i<n;i++{s=s*48271%2147483647;code=((code<<2)|uint32(s&3))&1023;if i>=4{m[code]++}};var sum uint64;for k,v:=range m{sum+=uint64(k+1)*v};return sum }
func matmul(n int) uint64 { a:=make([]float64,n*n);b:=make([]float64,n*n);for i:=0;i<n;i++{for k:=0;k<n;k++{a[i*n+k]=float64((i*17+k*13)%101)/101}};for k:=0;k<n;k++{for j:=0;j<n;j++{b[k*n+j]=float64((k*7+j*19)%103)/103}};total:=0.0;for i:=0;i<n;i++{for j:=0;j<n;j++{s:=0.0;for k:=0;k<n;k++{s+=a[i*n+k]*b[k*n+j]};total+=s*float64(1+(i*n+j)%17)}};return uint64(math.Round(total*1e6)) }
func sieve(n int) uint64 { p:=make([]bool,n+1);for i:=2;i<=n;i++{p[i]=true};for i:=2;i*i<=n;i++{if p[i]{for j:=i*i;j<=n;j+=i{p[j]=false}}};var c,s uint64;for i:=2;i<=n;i++{if p[i]{c++;s+=uint64(i)}};return c<<32|s }
func values(n int)[]int32{a:=make([]int32,n);s:=uint64(1);for i:=range a{s=s*48271%2147483647;a[i]=int32(s)};return a}
func sortChecksum(a []int32)uint64{var s uint64;for i,x:=range a{if i>0&&a[i-1]>x{panic("sort verification failed")};s+=uint64(x)};return s<<32 ^ uint64(a[0]^a[len(a)-1])}
func quicksort(n int)uint64{a:=values(n);sort.Slice(a,func(i,j int)bool{return a[i]<a[j]});return sortChecksum(a)}
func mergesort(n int)uint64{a:=values(n);t:=make([]int32,n);for w:=1;w<n;w*=2{for lo:=0;lo<n;lo+=2*w{mid:=lo+w;if mid>n{mid=n};hi:=lo+2*w;if hi>n{hi=n};i,j,k:=lo,mid,lo;for i<mid&&j<hi{if a[i]<=a[j]{t[k]=a[i];i++}else{t[k]=a[j];j++};k++};for i<mid{t[k]=a[i];i++;k++};for j<hi{t[k]=a[j];j++;k++}};a,t=t,a};return sortChecksum(a)}
func stringBuild(n int)uint64{b:=make([]byte,n);for i:=range b{b[i]=byte(32+(i*17+11)%95)};h:=uint64(1469598103934665603);for _,x:=range b{h=(h^uint64(x))*1099511628211};return h}
func jsonParse(n int)uint64{row:=[]byte(`{"id":12345,"score":678,"active":true,"name":"rey"}`);var x struct{ID int `json:"id"`;Score int `json:"score"`;Active bool `json:"active"`;Name string `json:"name"`};var one uint64;for i:=0;i<n;i++{if json.Unmarshal(row,&x)!=nil{panic("json parse failed")};one+=uint64(x.ID+x.Score+boolInt(x.Active)+len(x.Name))};return one}
func boolInt(x bool)int{if x{return 1};return 0}
func main(){if len(os.Args)!=2{os.Exit(2)};name:=os.Args[1];sizes:=map[string]int{"fib-recursive":35,"n-body":1000,"spectral-norm":100,"mandelbrot":250,"binary-trees":15,"fannkuch-redux":8,"fasta":200000,"k-nucleotide":200000,"float-matmul":96,"sieve":2000000,"quicksort-10m":10000000,"mergesort-10m":10000000,"string-building":500000,"json-ish-parse":100000};n,ok:=sizes[name];if !ok{os.Exit(2)};var sum uint64;switch name{case"fib-recursive":sum=fib(35);case"n-body":sum=nbody(n);case"spectral-norm":sum=spectral(n);case"mandelbrot":sum=mandelbrot(n);case"binary-trees":sum=binaryTrees(n);case"fannkuch-redux":sum=fannkuch(n);case"fasta":sum=fasta(n);case"k-nucleotide":sum=knucleotide(n);case"float-matmul":sum=matmul(n);case"sieve":sum=sieve(n);case"quicksort-10m":sum=quicksort(n);case"mergesort-10m":sum=mergesort(n);case"string-building":sum=stringBuild(n);case"json-ish-parse":sum=jsonParse(n)};fmt.Printf("checksum=%d processed=%d\n",sum,n)}

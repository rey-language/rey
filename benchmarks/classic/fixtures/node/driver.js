'use strict';
const MASK64 = (1n << 64n) - 1n;
const sizes = {
  'fib-recursive': 35, 'n-body': 1000, 'spectral-norm': 100, 'mandelbrot': 250,
  'binary-trees': 15, 'fannkuch-redux': 8, 'fasta': 200000, 'k-nucleotide': 200000,
  'float-matmul': 96, 'sieve': 2000000, 'quicksort-10m': 10000000,
  'mergesort-10m': 10000000, 'string-building': 500000, 'json-ish-parse': 100000
};
const fib = n => n < 2 ? BigInt(n) : fib(n - 1) + fib(n - 2);

function nbody(steps) {
  const p = [[-1,0,0],[1,0,0],[0,0,0]], v = [[0,-.15,0],[0,.15,0],[0,0,0]], m = [1,1,1];
  for (let s=0;s<steps;s++) {
    for (let i=0;i<3;i++) for(let j=i+1;j<3;j++) {
      const d=[p[j][0]-p[i][0],p[j][1]-p[i][1],p[j][2]-p[i][2]];
      const d2=d[0]*d[0]+d[1]*d[1]+d[2]*d[2], scale=.001/(d2*Math.sqrt(d2));
      for(let k=0;k<3;k++){v[i][k]+=d[k]*scale*m[j];v[j][k]-=d[k]*scale*m[i];}
    }
    for(let i=0;i<3;i++)for(let k=0;k<3;k++)p[i][k]+=v[i][k];
  }
  let e=0;
  for(let i=0;i<3;i++){
    for(let k=0;k<3;k++)e+=.5*m[i]*v[i][k]*v[i][k];
    for(let j=i+1;j<3;j++){let d2=0;for(let k=0;k<3;k++){const d=p[j][k]-p[i][k];d2+=d*d;}e-=m[i]*m[j]/Math.sqrt(d2);}
  }
  return BigInt(Math.round(e*1e9));
}
function matA(i,j){const q=i+j;return 1/(q*(q+1)/2+i+1);}
function spectral(n){let u=new Float64Array(n).fill(1),v=new Float64Array(n);for(let z=0;z<10;z++){for(let i=0;i<n;i++){let s=0;for(let j=0;j<n;j++)s+=matA(i,j)*u[j];v[i]=s;}for(let i=0;i<n;i++){let s=0;for(let j=0;j<n;j++)s+=matA(j,i)*v[j];u[i]=s;}}let vv=0,uu=0;for(let i=0;i<n;i++){vv+=v[i]*v[i];uu+=u[i]*u[i];}return BigInt(Math.round(Math.sqrt(vv/uu)*1e12));}
function mandelbrot(n){let inside=0;for(let y=0;y<n;y++){const ci=2*y/n-1;for(let x=0;x<n;x++){const cr=2.5*x/n-2;let zr=0,zi=0,it=0;while(zr*zr+zi*zi<=4&&it<50){const nr=zr*zr-zi*zi+cr,ni=2*zr*zi+ci;zr=nr;zi=ni;it++;}if(it===50)inside++;}}return BigInt(inside);}
function treeMake(d){return d===0?null:[treeMake(d-1),treeMake(d-1)];}
function treeCheck(t){return t===null?1:1+treeCheck(t[0])+treeCheck(t[1]);}
function binaryTrees(depth){let sum=0n;for(let d=4;d<=depth;d+=2){const reps=1<<(depth-d+4);for(let i=0;i<reps;i++)sum+=BigInt(treeCheck(treeMake(d)));}return sum;}
function nextPerm(p){let i=p.length-2;while(i>=0&&p[i]>=p[i+1])i--;if(i<0)return false;let j=p.length-1;while(p[j]<=p[i])j--;[p[i],p[j]]=[p[j],p[i]];for(let a=i+1,b=p.length-1;a<b;a++,b--)[p[a],p[b]]=[p[b],p[a]];return true;}
function fannkuch(n){const p=Array.from({length:n},(_,i)=>i),q=new Array(n),count=new Array(n).fill(0);let sign=1,max=0,sum=0,r=n;for(;;){while(r!==1){count[r-1]=r;r--;}if(p[0]!==0){for(let i=0;i<n;i++)q[i]=p[i];let f=0;while(q[0]!==0){const k=q[0];for(let a=0,b=k;a<b;a++,b--)[q[a],q[b]]=[q[b],q[a]];f++;}max=Math.max(max,f);sum+=sign*f;}for(;;){if(r===n)return BigInt.asUintN(64,(BigInt(max)<<32n)^BigInt(sum));const first=p[0];for(let i=0;i<r;i++)p[i]=p[i+1];p[r]=first;count[r]--;if(count[r]>0)break;r++;}sign=-sign;}}
function fasta(n){const a=Buffer.from('ACGT');let s=1,h=1469598103934665603n;for(let i=0;i<n;i++){s=s*48271%2147483647;h=((h^BigInt(a[s&3]))*1099511628211n)&MASK64;}return h;}
function knucleotide(n){const map=new Map();let s=1,code=0;for(let i=0;i<n;i++){s=s*48271%2147483647;code=((code<<2)|(s&3))&1023;if(i>=4)map.set(code,(map.get(code)||0)+1);}let sum=0n;for(const [k,v] of map)sum+=BigInt(k+1)*BigInt(v);return sum;}
function matmul(n){const a=new Float64Array(n*n),b=new Float64Array(n*n);for(let i=0;i<n;i++)for(let k=0;k<n;k++)a[i*n+k]=(i*17+k*13)%101/101;for(let k=0;k<n;k++)for(let j=0;j<n;j++)b[k*n+j]=(k*7+j*19)%103/103;let total=0;for(let i=0;i<n;i++)for(let j=0;j<n;j++){let s=0;for(let k=0;k<n;k++)s+=a[i*n+k]*b[k*n+j];total+=s*(1+(i*n+j)%17);}return BigInt(Math.round(total*1e6));}
function sieve(n){const p=new Uint8Array(n+1).fill(1);p[0]=p[1]=0;for(let i=2;i*i<=n;i++)if(p[i])for(let j=i*i;j<=n;j+=i)p[j]=0;let c=0n,s=0n;for(let i=2;i<=n;i++)if(p[i]){c++;s+=BigInt(i);}return(c<<32n)|s;}
function values(n){const a=new Int32Array(n);let s=1;for(let i=0;i<n;i++){s=s*48271%2147483647;a[i]=s;}return a;}
function sortCheck(a){let s=0n;for(let i=0;i<a.length;i++){if(i&&a[i-1]>a[i])throw Error('sort verification failed');s+=BigInt(a[i]);}return((s<<32n)^BigInt(a[0]^a[a.length-1]))&MASK64;}
function quicksort(n){const a=values(n);a.sort((x,y)=>x-y);return sortCheck(a);}
function mergesort(n){let a=values(n),t=new Int32Array(n);for(let w=1;w<n;w*=2){for(let lo=0;lo<n;lo+=2*w){const mid=Math.min(lo+w,n),hi=Math.min(lo+2*w,n);let i=lo,j=mid,k=lo;while(i<mid&&j<hi)t[k++]=a[i]<=a[j]?a[i++]:a[j++];while(i<mid)t[k++]=a[i++];while(j<hi)t[k++]=a[j++];}[a,t]=[t,a];}return sortCheck(a);}
function stringBuild(n){const a=new Array(n);for(let i=0;i<n;i++)a[i]=String.fromCharCode(32+(i*17+11)%95);const b=Buffer.from(a.join(''),'ascii');let h=1469598103934665603n;for(const x of b)h=((h^BigInt(x))*1099511628211n)&MASK64;return h;}
function jsonParse(n){const text='{"id":12345,"score":678,"active":true,"name":"rey"}';let s=0;for(let i=0;i<n;i++){const x=JSON.parse(text);s+=x.id+x.score+(x.active?1:0)+x.name.length;}return BigInt(s);}
const funcs={'fib-recursive':n=>fib(35),'n-body':n=>nbody(n),'spectral-norm':n=>spectral(n),'mandelbrot':n=>mandelbrot(n),'binary-trees':n=>binaryTrees(n),'fannkuch-redux':n=>fannkuch(n),'fasta':n=>fasta(n),'k-nucleotide':n=>knucleotide(n),'float-matmul':n=>matmul(n),'sieve':n=>sieve(n),'quicksort-10m':n=>quicksort(n),'mergesort-10m':n=>mergesort(n),'string-building':n=>stringBuild(n),'json-ish-parse':n=>jsonParse(n)};
const name=process.argv[2];if(!funcs[name]){console.error('unknown benchmark');process.exit(2);}console.log(`checksum=${funcs[name](sizes[name])} processed=${sizes[name]}`);

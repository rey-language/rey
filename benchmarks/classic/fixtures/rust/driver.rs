use std::collections::HashMap;
use std::env;

fn fib(n: u32) -> u64 { if n < 2 { n as u64 } else { fib(n - 1) + fib(n - 2) } }
fn nbody(steps: usize) -> u64 {
    let mut p=[[-1.0,0.0,0.0],[1.0,0.0,0.0],[0.0,0.0,0.0]];
    let mut v=[[0.0,-0.15,0.0],[0.0,0.15,0.0],[0.0,0.0,0.0]];
    let m=[1.0,1.0,1.0];
    for _ in 0..steps { for i in 0..3 { for j in i+1..3 {
        let mut d=[0.0f64;3];let mut d2: f64=0.0;for k in 0..3{d[k]=p[j][k]-p[i][k];d2+=d[k]*d[k];}
        let scale=0.001/(d2*d2.sqrt());for k in 0..3{v[i][k]+=d[k]*scale*m[j];v[j][k]-=d[k]*scale*m[i];}
    }}for i in 0..3{for k in 0..3{p[i][k]+=v[i][k];}}}
    let mut e: f64=0.0;for i in 0..3{for k in 0..3{e+=0.5*m[i]*v[i][k]*v[i][k];}for j in i+1..3{let mut d2: f64=0.0;for k in 0..3{let d=p[j][k]-p[i][k];d2+=d*d;}e-=m[i]*m[j]/d2.sqrt();}}
    (e*1e9).round() as u64
}
fn aa(i:usize,j:usize)->f64{let q=i+j;1.0/((q*(q+1)/2+i+1) as f64)}
fn spectral(n:usize)->u64{let mut u=vec![1.0;n];let mut v=vec![0.0;n];for _ in 0..10{for i in 0..n{let mut s=0.0;for j in 0..n{s+=aa(i,j)*u[j];}v[i]=s;}for i in 0..n{let mut s=0.0;for j in 0..n{s+=aa(j,i)*v[j];}u[i]=s;}}let mut vv=0.0;let mut uu=0.0;for i in 0..n{vv+=v[i]*v[i];uu+=u[i]*u[i];}( (vv/uu).sqrt()*1e12).round() as u64}
fn mandelbrot(n:usize)->u64{let mut inside=0;for y in 0..n{let ci=2.0*y as f64/n as f64-1.0;for x in 0..n{let cr=2.5*x as f64/n as f64-2.0;let(mut zr,mut zi,mut it)=(0.0,0.0,0);while zr*zr+zi*zi<=4.0&&it<50{let nr=zr*zr-zi*zi+cr;let ni=2.0*zr*zi+ci;zr=nr;zi=ni;it+=1;}if it==50{inside+=1;}}}inside}
struct Tree{left:Option<Box<Tree>>,right:Option<Box<Tree>>}
fn tree_make(d:u32)->Option<Box<Tree>>{if d==0{None}else{Some(Box::new(Tree{left:tree_make(d-1),right:tree_make(d-1)}))}}
fn tree_check(t:&Option<Box<Tree>>)->u64{match t{None=>1,Some(node)=>1+tree_check(&node.left)+tree_check(&node.right)}}
fn binary_trees(d:u32)->u64{let mut total=0;let mut x=4;while x<=d{let reps=1u64<<(d-x+4);for _ in 0..reps{let t=tree_make(x);total+=tree_check(&t);}x+=2;}total}
fn reverse(a:&mut[i32]){a.reverse();}
fn fannkuch(n:usize)->u64{let mut p:Vec<i32>=(0..n as i32).collect();let mut q=vec![0;n];let mut count=vec![0usize;n];let(mut sign,mut maxf,mut sum,mut r)=(1i64,0i64,0i64,n);loop{while r!=1{count[r-1]=r;r-=1;}if p[0]!=0{q.copy_from_slice(&p);let mut f=0i64;while q[0]!=0{let k=q[0] as usize;reverse(&mut q[..=k]);f+=1;}maxf=maxf.max(f);sum+=sign*f;}loop{if r==n{return((maxf as u64)<<32)^(sum as u64);}let first=p[0];for i in 0..r{p[i]=p[i+1];}p[r]=first;count[r]-=1;if count[r]>0{break;}r+=1;}sign=-sign;}}
fn fasta(n:usize)->u64{let a=b"ACGT";let(mut s,mut h)=(1u64,1469598103934665603u64);for _ in 0..n{s=s*48271%2147483647;h=(h^a[(s&3)as usize]as u64).wrapping_mul(1099511628211);}h}
fn knucleotide(n:usize)->u64{let mut map:HashMap<u32,u64>=HashMap::new();let(mut s,mut code)=(1u64,0u32);for i in 0..n{s=s*48271%2147483647;code=((code<<2)|(s&3)as u32)&1023;if i>=4{*map.entry(code).or_insert(0)+=1;}}map.iter().map(|(k,v)|(k+1)as u64*v).sum()}
fn matmul(n:usize)->u64{let mut a=vec![0.0;n*n];let mut b=vec![0.0;n*n];for i in 0..n{for k in 0..n{a[i*n+k]=((i*17+k*13)%101)as f64/101.0;}}for k in 0..n{for j in 0..n{b[k*n+j]=((k*7+j*19)%103)as f64/103.0;}}let mut total=0.0;for i in 0..n{for j in 0..n{let mut s=0.0;for k in 0..n{s+=a[i*n+k]*b[k*n+j];}total+=s*(1+(i*n+j)%17)as f64;}}(total*1e6).round() as u64}
fn sieve(n:usize)->u64{let mut p=vec![true;n+1];p[0]=false;p[1]=false;for i in 2..=((n as f64).sqrt()as usize){if p[i]{let mut j=i*i;while j<=n{p[j]=false;j+=i;}}}let(mut c,mut s)=(0u64,0u64);for(i,x)in p.iter().enumerate(){if *x{c+=1;s+=i as u64;}}(c<<32)|s}
fn values(n:usize)->Vec<i32>{let mut a=vec![0;n];let mut s=1u64;for x in &mut a{s=s*48271%2147483647;*x=s as i32;}a}
fn sort_sum(a:&[i32])->u64{let mut s=0u64;for i in 0..a.len(){if i>0&&a[i-1]>a[i]{panic!("sort verification failed");}s+=a[i]as u64;}(s<<32)^((a[0]^a[a.len()-1])as u64)}
fn quicksort(n:usize)->u64{let mut a=values(n);a.sort_unstable();sort_sum(&a)}
fn mergesort(n:usize)->u64{let mut a=values(n);let mut t=vec![0i32;n];let mut w=1;while w<n{let mut lo=0;while lo<n{let mid=(lo+w).min(n);let hi=(lo+2*w).min(n);let(mut i,mut j,mut k)=(lo,mid,lo);while i<mid&&j<hi{if a[i]<=a[j]{t[k]=a[i];i+=1;}else{t[k]=a[j];j+=1;}k+=1;}while i<mid{t[k]=a[i];i+=1;k+=1;}while j<hi{t[k]=a[j];j+=1;k+=1;}lo+=2*w;}std::mem::swap(&mut a,&mut t);w*=2;}sort_sum(&a)}
fn string_build(n:usize)->u64{let mut bytes=Vec::with_capacity(n);for i in 0..n{bytes.push((32+(i*17+11)%95)as u8);}let mut h=1469598103934665603u64;for b in bytes{h=(h^b as u64).wrapping_mul(1099511628211);}h}
fn number_after(text:&[u8],needle:&[u8])->u64{let start=text.windows(needle.len()).position(|x|x==needle).unwrap()+needle.len();let mut n=0;for b in &text[start..]{if !b.is_ascii_digit(){break;}n=n*10+(b-b'0')as u64;}n}
fn json_parse(n:usize)->u64{let s=br#"{"id":12345,"score":678,"active":true,"name":"rey"}"#;let mut total=0;for _ in 0..n{total+=number_after(s,b"\"id\":")+number_after(s,b"\"score\":")+1+3;}total}
fn main(){let name=env::args().nth(1).unwrap_or_default();let n=match name.as_str(){"fib-recursive"=>35,"n-body"=>1000,"spectral-norm"=>100,"mandelbrot"=>250,"binary-trees"=>15,"fannkuch-redux"=>8,"fasta"=>200000,"k-nucleotide"=>200000,"float-matmul"=>96,"sieve"=>2000000,"quicksort-10m"|"mergesort-10m"=>10000000,"string-building"=>500000,"json-ish-parse"=>100000,_=>{eprintln!("unknown benchmark");std::process::exit(2)}};let x=match name.as_str(){"fib-recursive"=>fib(35),"n-body"=>nbody(n),"spectral-norm"=>spectral(n),"mandelbrot"=>mandelbrot(n),"binary-trees"=>binary_trees(n as u32),"fannkuch-redux"=>fannkuch(n),"fasta"=>fasta(n),"k-nucleotide"=>knucleotide(n),"float-matmul"=>matmul(n),"sieve"=>sieve(n),"quicksort-10m"=>quicksort(n),"mergesort-10m"=>mergesort(n),"string-building"=>string_build(n),_=>json_parse(n)};println!("checksum={} processed={}",x,n);}

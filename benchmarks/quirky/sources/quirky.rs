use std::{env, fs};
const MASK: u64 = u64::MAX;
const FNV_OFFSET: u32 = 2166136261;
const FNV_PRIME: u32 = 16777619;
fn fnv(bytes: &[u8]) -> u32 { let mut h=FNV_OFFSET; for b in bytes { h=(h ^ u32::from(*b)).wrapping_mul(FNV_PRIME); } h }
fn ack(m:i32,n:i32)->u64 { if m==0 {return (n+1) as u64;} if n==0{return ack(m-1,1);} ack(m-1,ack(m,n-1) as i32) }
fn collatz()->u64 { let(mut bn,mut bl)=(0,0); for start in 1u64..=20000 {let(mut n,mut l)=(start,1);while n!=1{n=if n%2==0{n/2}else{3*n+1};l+=1;}if l>bl{bn=start;bl=l;}}bn*1000+bl }
fn tak(x:i32,y:i32,z:i32)->u64 {if y>=x{return z as u64;}tak(tak(x-1,y,z) as i32,tak(y-1,z,x) as i32,tak(z-1,x,y) as i32)}
fn hofq()->u64 {let mut q=vec![0u64;20001];q[1]=1;q[2]=1;for i in 3..=20000{q[i]=q[i-q[i-1] as usize]+q[i-q[i-2] as usize];}q[20000]*1000000+q[19901..=20000].iter().sum::<u64>()}
fn brainfuck(path:&str,want:bool)->u64 {let src=fs::read(path).unwrap();let code:Vec<u8>=src.iter().copied().filter(|c|b"><+-.,[]".contains(c)).collect();let mut jump=vec![0usize;code.len()];let mut stack=Vec::new();for(i,c)in code.iter().enumerate(){if *c==b'['{stack.push(i);}else if *c==b']'{let j=stack.pop().unwrap();jump[i]=j;jump[j]=i;}}let mut tape=vec![0u8;30000];let mut out=Vec::new();let(mut ptr,mut ip)=(0usize,0usize);while ip<code.len(){match code[ip]{b'>'=>ptr=(ptr+1)%30000,b'<'=>ptr=(ptr+29999)%30000,b'+'=>tape[ptr]=tape[ptr].wrapping_add(1),b'-'=>tape[ptr]=tape[ptr].wrapping_sub(1),b'.'=>out.push(tape[ptr]),b','=>tape[ptr]=0,b'['=>if tape[ptr]==0{ip=jump[ip]},b']'=>if tape[ptr]!=0{ip=jump[ip]},_=>()}ip+=1;}if want&&out!=code{return MASK;}(fnv(&out)^(out.len() as u32)) as u64}
fn life()->u64 {let(mut a,mut b)=(vec![0u8;4096],vec![0u8;4096]);let mut seed=0xc0ffeeu64;for v in &mut a{seed=(seed*1103515245+12345)%2147483648;*v=((seed/65536)%2)as u8;}for _ in 0..64{for y in 0..64{for x in 0..64{let(xm,xp,ym,yp)=((x+63)%64,(x+1)%64,(y+63)%64,(y+1)%64);let i=y*64+x;let n=a[ym*64+xm]+a[ym*64+x]+a[ym*64+xp]+a[y*64+xm]+a[y*64+xp]+a[yp*64+xm]+a[yp*64+x]+a[yp*64+xp];b[i]=if n==3||(a[i]!=0&&n==2){1}else{0};}}std::mem::swap(&mut a,&mut b);}a.iter().enumerate().map(|(i,v)|(i as u64+1)*u64::from(*v)).sum()}
fn ant()->u64 {let mut c=vec![0u8;256*256];let(mut x,mut y,mut d)=(128usize,128usize,0usize);for _ in 0..50000{let at=y*256+x;if c[at]==0{d=(d+1)&3;c[at]=1}else{d=(d+3)&3;c[at]=0}match d{0=>y=(y+255)%256,1=>x=(x+1)%256,2=>y=(y+1)%256,_=>x=(x+255)%256}}let n:u64=c.iter().map(|v|u64::from(*v)).sum();n*100000+(y*256+x)as u64}
fn leibniz()->u64 {let mut s=0.0;for i in 0..500000{s+=(if i%2==0{1.0}else{-1.0})/(2.0*i as f64+1.0);} (4.0*s*1e9) as u64}
fn forth()->u64 {let mut sum=0;for _ in 0..20000{let mut stack:Vec<i64>=Vec::new();for op in ["3","4","+","DUP","*","DROP"]{match op{"3"=>stack.push(3),"4"=>stack.push(4),"+"=>{let a=stack.pop().unwrap();let b=stack.pop().unwrap();stack.push(a+b)},"DUP"=>stack.push(*stack.last().unwrap()),"*"=>{let a=stack.pop().unwrap();let b=stack.pop().unwrap();stack.push(a*b)},"DROP"=>sum+=stack.pop().unwrap() as u64,_=>()}}}sum}
struct Tiny{a:u64,b:u64}
fn allocstorm()->u64 {let mut sum=0;for base in (0..2000000u64).step_by(10000){let mut xs=Vec::with_capacity(10000);for i in 0..10000{let a=base+i;xs.push(Box::new(Tiny{a,b:a+21930}));}for x in &xs{sum+=x.a+x.b;}drop(xs);}sum}
struct Node{v:u64,next:Option<Box<Node>>}
fn linked()->u64 {let mut head=None;for i in 0..100000u64{head=Some(Box::new(Node{v:i,next:head}));}let mut sum=0u64;while let Some(node)=head{sum+=node.v*131;head=node.next;}sum}
fn branch()->u64 {let mut x=0x12345678u64;let mut total=0i64;for i in 0..500000i64{x=(x*1103515245+12345)%2147483648;if (x/65536)%2!=0{total+=i}else{total-=i}}(total as u64)&0x7fffffff}
fn overflow()->u64 {let mut x=4294967281u64;for _ in 0..1000000{x=(x*1664525+1013904223)%4294967296;}x%2147483648}
fn dispatch_one(x:u64)->u64 {include!("dispatch_match.inc")}
fn dispatch()->u64 {let mut x=0x9e3779b9u64;let mut sum=0;for _ in 0..200000{x=(x*1664525+1013904223)%4294967296;sum+=dispatch_one((x/4194304)%1024);}sum}
#[inline(never)] fn tail(n:u64,acc:u64)->u64 {if n==0{acc}else{tail(n-1,acc+1)}}
fn run(name:&str,fixtures:&str)->u64 {match name{"ackermann"=>(0..100).map(|_|ack(3,8)).sum(),"collatz"=>collatz(),"tak"=>(0..100).map(|_|tak(12,6,0)).sum(),"hofstadter_q"=>hofq(),"brainfuck_mandel"=>brainfuck(&format!("{fixtures}/mandel.b"),false),"game_of_life"=>life(),"langtons_ant"=>ant(),"leibniz_pi"=>leibniz(),"forth_interpreter"=>forth(),"allocation_storm"=>allocstorm(),"linked_list_churn"=>linked(),"branch_torture"=>branch(),"integer_overflow"=>overflow(),"quine_self_print"=>brainfuck(&format!("{fixtures}/quine505.b"),true),"huge_dispatch"=>dispatch(),"tail_call_loop"=>tail(6000,0),_=>0}}
fn main(){let a:Vec<String>=env::args().collect();if a.len()<2{std::process::exit(2)}let fixture=a.get(2).map(String::as_str).unwrap_or("benchmarks/quirky/fixtures");println!("checksum={}",run(&a[1],fixture));}

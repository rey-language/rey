const fs = require('node:fs');
const path = process.argv[3] || 'benchmarks/quirky/fixtures';
const MASK = (1n << 64n) - 1n;
const OFFSET = 2166136261n;
const PRIME = 16777619n;
const MASK32 = (1n << 32n) - 1n;
const fnv = bytes => { let h=OFFSET; for (const b of bytes) h=((h^BigInt(b))*PRIME)&MASK32; return h; };
function ack(m,n){ if(m===0)return n+1; if(n===0)return ack(m-1,1); return ack(m-1,ack(m,n-1)); }
function collatz(){let bn=0,bl=0;for(let s=1;s<=20000;s++){let n=s,l=1;while(n!==1){n=n%2===0?n/2:3*n+1;l++;}if(l>bl){bn=s;bl=l;}}return bn*1000+bl;}
function tak(x,y,z){if(y>=x)return z;return tak(tak(x-1,y,z),tak(y-1,z,x),tak(z-1,x,y));}
function hofq(){const n=20000,q=new Uint32Array(n+1);q[1]=q[2]=1;for(let i=3;i<=n;i++)q[i]=q[i-q[i-1]]+q[i-q[i-2]];let s=0;for(let i=n-99;i<=n;i++)s+=q[i];return q[n]*1000000+s;}
function brainfuck(file,wantQuine=false){const src=fs.readFileSync(file);const code=[];for(const c of src)if('><+-.,[]'.includes(String.fromCharCode(c)))code.push(c);const jumps=new Int32Array(code.length),stack=[];for(let i=0;i<code.length;i++){if(code[i]===91)stack.push(i);else if(code[i]===93){const j=stack.pop();jumps[i]=j;jumps[j]=i;}}const tape=new Uint8Array(30000),out=[];let ptr=0,ip=0;while(ip<code.length){switch(code[ip]){case 62:ptr=(ptr+1)%30000;break;case 60:ptr=(ptr+29999)%30000;break;case 43:tape[ptr]=(tape[ptr]+1)&255;break;case 45:tape[ptr]=(tape[ptr]-1)&255;break;case 46:out.push(tape[ptr]);break;case 44:tape[ptr]=0;break;case 91:if(!tape[ptr])ip=jumps[ip];break;case 93:if(tape[ptr])ip=jumps[ip];break;}ip++;}const bytes=Buffer.from(out);if(wantQuine&&!bytes.equals(Buffer.from(code)))return MASK;return fnv(bytes)^BigInt(bytes.length);}
function life(){const w=64,h=64,N=w*h,a=new Uint8Array(N),b=new Uint8Array(N);let seed=0xc0ffeen;for(let i=0;i<N;i++){seed=(seed*1103515245n+12345n)%2147483648n;a[i]=Number((seed/65536n)%2n);}for(let g=0;g<64;g++){for(let y=0;y<h;y++)for(let x=0;x<w;x++){const xm=(x+w-1)%w,xp=(x+1)%w,ym=(y+h-1)%h,yp=(y+1)%h,i=y*w+x;const n=a[ym*w+xm]+a[ym*w+x]+a[ym*w+xp]+a[y*w+xm]+a[y*w+xp]+a[yp*w+xm]+a[yp*w+x]+a[yp*w+xp];b[i]=n===3||(a[i]&&n===2)?1:0;}a.set(b);}let sum=0;for(let i=0;i<N;i++)sum+=(i+1)*a[i];return sum;}
function ant(){const w=256,h=256,c=new Uint8Array(w*h);let x=w>>1,y=h>>1,d=0;for(let i=0;i<50000;i++){const at=y*w+x;if(c[at]===0){d=(d+1)&3;c[at]=1;}else{d=(d+3)&3;c[at]=0;}if(d===0)y=(y+h-1)%h;else if(d===1)x=(x+1)%w;else if(d===2)y=(y+1)%h;else x=(x+w-1)%w;}let n=0;for(const v of c)n+=v;return n*100000+y*w+x;}
function leibniz(){let s=0;for(let i=0;i<500000;i++)s+=(i%2===0?1:-1)/(2*i+1);return Math.trunc(4*s*1e9);}
function forth(){const code=['3','4','+','DUP','*','DROP'],stack=[];let sum=0;for(let i=0;i<20000;i++)for(const op of code){if(/^\d+$/.test(op))stack.push(Number(op));else if(op==='+')stack.push(stack.pop()+stack.pop());else if(op==='*')stack.push(stack.pop()*stack.pop());else if(op==='DUP')stack.push(stack.at(-1));else if(op==='DROP')sum+=stack.pop();}return sum;}
function alloc(){let sum=0;for(let base=0;base<2000000;base+=10000){const xs=[];for(let i=base;i<base+10000;i++)xs.push({a:i,b:i+21930});for(const x of xs)sum+=x.a+x.b;xs.length=0;}return sum;}
function linked(){let head=null;for(let i=0;i<100000;i++)head={v:i,next:head};let sum=0n;while(head){sum+=BigInt(head.v)*131n;head=head.next;}return sum;}
function branch(){let x=0x12345678n,total=0n;for(let i=0;i<500000;i++){x=(x*1103515245n+12345n)%2147483648n;if((x/65536n)%2n)total+=BigInt(i);else total-=BigInt(i);}return total&0x7fffffffn;}
function overflow(){let x=4294967281n;for(let i=0;i<1000000;i++)x=(x*1664525n+1013904223n)%4294967296n;return x%2147483648n;}
function dispatch(){let x=0x9e3779b9n,sum=0;const table=Array.from({length:1024},(_,i)=>i*17+3);for(let i=0;i<200000;i++){x=(x*1664525n+1013904223n)%4294967296n;sum+=table[Number((x/4194304n)%1024n)];}return sum;}
function tail(n,acc=0){return n===0?acc:tail(n-1,acc+1);}
function ackbench(){let s=0;for(let i=0;i<100;i++)s+=ack(3,8);return s;}
function takbench(){let s=0;for(let i=0;i<100;i++)s+=tak(12,6,0);return s;}
const ops={ackermann:ackbench,collatz,tak:takbench,hofstadter_q:hofq,brainfuck_mandel:()=>brainfuck(`${path}/mandel.b`),game_of_life:life,langtons_ant:ant,leibniz_pi:leibniz,forth_interpreter:forth,allocation_storm:alloc,linked_list_churn:linked,branch_torture:branch,integer_overflow:overflow,quine_self_print:()=>brainfuck(`${path}/quine505.b`,true),huge_dispatch:dispatch,tail_call_loop:()=>tail(6000)};
const name=process.argv[2];if(!ops[name])process.exit(2);console.log(`checksum=${ops[name]().toString()}`);

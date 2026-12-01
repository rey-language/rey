import Base

def fib(n: Nat) -> U32:
  match n:
    case 0n:
      0
    case 1n:
      1
    case 2n+ +p:
      a b = fib(1n+p) fib(p)
      (a + b : U32)

def main() -> IO(Unit):
  do IO<Unit>:
    IO.print("checksum=" ++ U32.show(fib(35n)) ++ " processed=35\n")

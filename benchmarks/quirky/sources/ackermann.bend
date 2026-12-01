import Base

@unsafe
def ack(+m: U32, +n: U32) -> U32:
  match m:
    case 0:
      (n + 1 : U32)
    case _:
      match n:
        case 0:
          ack((m - 1 : U32), 1)
        case _:
          ack((m - 1 : U32), ack(m, (n - 1 : U32)))

def main() -> U32:
  ack(3, 8)

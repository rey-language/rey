import Base

@unsafe
def tail(+n: U32, +acc: U32) -> U32:
  match n:
    case 0:
      acc
    case _:
      tail((n - 1 : U32), (acc + 1 : U32))

def main() -> U32:
  tail(6000, 0)

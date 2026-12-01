import Base

@unsafe
def forth_step(+pc: U32, +a: U32, +b: U32, +top: U32, +total: U32) -> U32:
  match pc:
    case 0:
      forth_step(1, 3, b, (top + 1 : U32), total)
    case 1:
      forth_step(2, a, 4, (top + 1 : U32), total)
    case 2:
      forth_step(3, (a + b : U32), 0, 1, total)
    case 3:
      forth_step(4, a, a, 2, total)
    case 4:
      forth_step(5, (a * b : U32), 0, 1, total)
    case 5:
      forth_step(6, 0, 0, 0, (total + a : U32))
    case _:
      total

@unsafe
def forth_repeat(+n: U32, +total: U32) -> U32:
  match n:
    case 0:
      total
    case _:
      forth_repeat((n - 1 : U32), forth_step(0, 0, 0, 0, total))

def main() -> U32:
  forth_repeat(20000, 0)

package main

import (
	"fmt"
	"math"
	"os"
	"strings"
)

const mask uint64 = math.MaxUint64
const fnvOffset uint32 = 2166136261
const fnvPrime uint32 = 16777619

func fnv(p []byte) uint32 {
	h := fnvOffset
	for _, b := range p {
		h = (h ^ uint32(b)) * fnvPrime
	}
	return h
}
func ack(m, n int) uint64 {
	if m == 0 {
		return uint64(n + 1)
	}
	if n == 0 {
		return ack(m-1, 1)
	}
	return ack(m-1, int(ack(m, n-1)))
}
func collatz() uint64 {
	var bn, bl uint64
	for start := uint64(1); start <= 20000; start++ {
		n, l := start, uint64(1)
		for n != 1 {
			if n%2 == 0 {
				n /= 2
			} else {
				n = 3*n + 1
			}
			l++
		}
		if l > bl {
			bn, bl = start, l
		}
	}
	return bn*1000 + bl
}
func tak(x, y, z int) int {
	if y >= x {
		return z
	}
	return tak(tak(x-1, y, z), tak(y-1, z, x), tak(z-1, x, y))
}
func hofq() uint64 {
	q := make([]uint64, 20001)
	q[1], q[2] = 1, 1
	for i := 3; i <= 20000; i++ {
		q[i] = q[i-int(q[i-1])] + q[i-int(q[i-2])]
	}
	var s uint64
	for i := 19901; i <= 20000; i++ {
		s += q[i]
	}
	return q[20000]*1000000 + s
}
func brainfuck(path string, want bool) uint64 {
	src, e := os.ReadFile(path)
	if e != nil {
		return 0
	}
	raw := []byte{}
	for _, c := range src {
		if strings.ContainsRune("><+-.,[]", rune(c)) {
			raw = append(raw, c)
		}
	}
	jump := make([]int, len(raw))
	stack := []int{}
	for i, c := range raw {
		if c == '[' {
			stack = append(stack, i)
		} else if c == ']' {
			j := stack[len(stack)-1]
			stack = stack[:len(stack)-1]
			jump[i], jump[j] = j, i
		}
	}
	tape := make([]byte, 30000)
	out := []byte{}
	ptr, ip := 0, 0
	for ip < len(raw) {
		switch raw[ip] {
		case '>':
			ptr = (ptr + 1) % 30000
		case '<':
			ptr = (ptr + 29999) % 30000
		case '+':
			tape[ptr]++
		case '-':
			tape[ptr]--
		case '.':
			out = append(out, tape[ptr])
		case ',':
			tape[ptr] = 0
		case '[':
			if tape[ptr] == 0 {
				ip = jump[ip]
			}
		case ']':
			if tape[ptr] != 0 {
				ip = jump[ip]
			}
		}
		ip++
	}
	if want && !equal(out, raw) {
		return mask
	}
	return uint64(fnv(out) ^ uint32(len(out)))
}
func equal(a, b []byte) bool {
	if len(a) != len(b) {
		return false
	}
	for i := range a {
		if a[i] != b[i] {
			return false
		}
	}
	return true
}
func life() uint64 {
	const w, h = 64, 64
	a := make([]byte, w*h)
	b := make([]byte, w*h)
	seed := uint64(0xc0ffee)
	for i := range a {
		seed = (seed*1103515245 + 12345) % 2147483648
		a[i] = byte((seed / 65536) % 2)
	}
	for g := 0; g < 64; g++ {
		for y := 0; y < h; y++ {
			for x := 0; x < w; x++ {
				xm, xp, ym, yp := (x+w-1)%w, (x+1)%w, (y+h-1)%h, (y+1)%h
				at := y*w + x
				n := a[ym*w+xm] + a[ym*w+x] + a[ym*w+xp] + a[y*w+xm] + a[y*w+xp] + a[yp*w+xm] + a[yp*w+x] + a[yp*w+xp]
				if n == 3 || (a[at] != 0 && n == 2) {
					b[at] = 1
				} else {
					b[at] = 0
				}
			}
		}
		copy(a, b)
	}
	var sum uint64
	for i, v := range a {
		sum += uint64(i+1) * uint64(v)
	}
	return sum
}
func ant() uint64 {
	const w, h = 256, 256
	c := make([]byte, w*h)
	x, y, d := w/2, h/2, 0
	for i := 0; i < 50000; i++ {
		at := y*w + x
		if c[at] == 0 {
			d = (d + 1) & 3
			c[at] = 1
		} else {
			d = (d + 3) & 3
			c[at] = 0
		}
		switch d {
		case 0:
			y = (y + h - 1) % h
		case 1:
			x = (x + 1) % w
		case 2:
			y = (y + 1) % h
		case 3:
			x = (x + w - 1) % w
		}
	}
	var n uint64
	for _, v := range c {
		n += uint64(v)
	}
	return n*100000 + uint64(y*w+x)
}
func leibniz() uint64 {
	s := 0.0
	for i := 0; i < 500000; i++ {
		if i%2 == 0 {
			s += 1 / float64(2*i+1)
		} else {
			s -= 1 / float64(2*i+1)
		}
	}
	return uint64(4 * s * 1e9)
}
func forth() uint64 {
	var sum uint64
	for i := 0; i < 20000; i++ {
		stack := []int{}
		for _, op := range []string{"3", "4", "+", "DUP", "*", "DROP"} {
			switch op {
			case "3":
				stack = append(stack, 3)
			case "4":
				stack = append(stack, 4)
			case "+":
				a := stack[len(stack)-1]
				stack = stack[:len(stack)-1]
				b := stack[len(stack)-1]
				stack = stack[:len(stack)-1]
				stack = append(stack, a+b)
			case "DUP":
				stack = append(stack, stack[len(stack)-1])
			case "*":
				a := stack[len(stack)-1]
				stack = stack[:len(stack)-1]
				b := stack[len(stack)-1]
				stack = stack[:len(stack)-1]
				stack = append(stack, a*b)
			case "DROP":
				sum += uint64(stack[len(stack)-1])
				stack = stack[:len(stack)-1]
			}
		}
	}
	return sum
}

type Tiny struct{ a, b uint64 }

func allocstorm() uint64 {
	var sum uint64
	for base := uint64(0); base < 2000000; base += 10000 {
		xs := make([]*Tiny, 10000)
		for i := range xs {
			v := base + uint64(i)
			xs[i] = &Tiny{v, v + 21930}
		}
		for _, x := range xs {
			sum += x.a + x.b
		}
		xs = nil
	}
	return sum
}

type Node struct {
	v    uint64
	next *Node
}

func linked() uint64 {
	var head *Node
	for i := uint64(0); i < 100000; i++ {
		head = &Node{i, head}
	}
	var sum uint64
	for head != nil {
		sum += head.v * 131
		head = head.next
	}
	return sum
}
func branch() uint64 {
	x := uint64(0x12345678)
	var total int64
	for i := 0; i < 500000; i++ {
		x = (x*1103515245 + 12345) % 2147483648
		if (x/65536)%2 != 0 {
			total += int64(i)
		} else {
			total -= int64(i)
		}
	}
	return uint64(total) & 0x7fffffff
}
func overflow() uint64 {
	x := uint64(4294967281)
	for i := 0; i < 1000000; i++ {
		x = (x*1664525 + 1013904223) % 4294967296
	}
	return x % 2147483648
}
func dispatchOne(x uint64) uint64 {
	switch x {
	case 0:
		return uint64(0*17 + 3)
	case 1:
		return uint64(1*17 + 3)
	case 2:
		return uint64(2*17 + 3)
	case 3:
		return uint64(3*17 + 3)
	case 4:
		return uint64(4*17 + 3)
	case 5:
		return uint64(5*17 + 3)
	case 6:
		return uint64(6*17 + 3)
	case 7:
		return uint64(7*17 + 3)
	case 8:
		return uint64(8*17 + 3)
	case 9:
		return uint64(9*17 + 3)
	case 10:
		return uint64(10*17 + 3)
	case 11:
		return uint64(11*17 + 3)
	case 12:
		return uint64(12*17 + 3)
	case 13:
		return uint64(13*17 + 3)
	case 14:
		return uint64(14*17 + 3)
	case 15:
		return uint64(15*17 + 3)
	case 16:
		return uint64(16*17 + 3)
	case 17:
		return uint64(17*17 + 3)
	case 18:
		return uint64(18*17 + 3)
	case 19:
		return uint64(19*17 + 3)
	case 20:
		return uint64(20*17 + 3)
	case 21:
		return uint64(21*17 + 3)
	case 22:
		return uint64(22*17 + 3)
	case 23:
		return uint64(23*17 + 3)
	case 24:
		return uint64(24*17 + 3)
	case 25:
		return uint64(25*17 + 3)
	case 26:
		return uint64(26*17 + 3)
	case 27:
		return uint64(27*17 + 3)
	case 28:
		return uint64(28*17 + 3)
	case 29:
		return uint64(29*17 + 3)
	case 30:
		return uint64(30*17 + 3)
	case 31:
		return uint64(31*17 + 3)
	case 32:
		return uint64(32*17 + 3)
	case 33:
		return uint64(33*17 + 3)
	case 34:
		return uint64(34*17 + 3)
	case 35:
		return uint64(35*17 + 3)
	case 36:
		return uint64(36*17 + 3)
	case 37:
		return uint64(37*17 + 3)
	case 38:
		return uint64(38*17 + 3)
	case 39:
		return uint64(39*17 + 3)
	case 40:
		return uint64(40*17 + 3)
	case 41:
		return uint64(41*17 + 3)
	case 42:
		return uint64(42*17 + 3)
	case 43:
		return uint64(43*17 + 3)
	case 44:
		return uint64(44*17 + 3)
	case 45:
		return uint64(45*17 + 3)
	case 46:
		return uint64(46*17 + 3)
	case 47:
		return uint64(47*17 + 3)
	case 48:
		return uint64(48*17 + 3)
	case 49:
		return uint64(49*17 + 3)
	case 50:
		return uint64(50*17 + 3)
	case 51:
		return uint64(51*17 + 3)
	case 52:
		return uint64(52*17 + 3)
	case 53:
		return uint64(53*17 + 3)
	case 54:
		return uint64(54*17 + 3)
	case 55:
		return uint64(55*17 + 3)
	case 56:
		return uint64(56*17 + 3)
	case 57:
		return uint64(57*17 + 3)
	case 58:
		return uint64(58*17 + 3)
	case 59:
		return uint64(59*17 + 3)
	case 60:
		return uint64(60*17 + 3)
	case 61:
		return uint64(61*17 + 3)
	case 62:
		return uint64(62*17 + 3)
	case 63:
		return uint64(63*17 + 3)
	case 64:
		return uint64(64*17 + 3)
	case 65:
		return uint64(65*17 + 3)
	case 66:
		return uint64(66*17 + 3)
	case 67:
		return uint64(67*17 + 3)
	case 68:
		return uint64(68*17 + 3)
	case 69:
		return uint64(69*17 + 3)
	case 70:
		return uint64(70*17 + 3)
	case 71:
		return uint64(71*17 + 3)
	case 72:
		return uint64(72*17 + 3)
	case 73:
		return uint64(73*17 + 3)
	case 74:
		return uint64(74*17 + 3)
	case 75:
		return uint64(75*17 + 3)
	case 76:
		return uint64(76*17 + 3)
	case 77:
		return uint64(77*17 + 3)
	case 78:
		return uint64(78*17 + 3)
	case 79:
		return uint64(79*17 + 3)
	case 80:
		return uint64(80*17 + 3)
	case 81:
		return uint64(81*17 + 3)
	case 82:
		return uint64(82*17 + 3)
	case 83:
		return uint64(83*17 + 3)
	case 84:
		return uint64(84*17 + 3)
	case 85:
		return uint64(85*17 + 3)
	case 86:
		return uint64(86*17 + 3)
	case 87:
		return uint64(87*17 + 3)
	case 88:
		return uint64(88*17 + 3)
	case 89:
		return uint64(89*17 + 3)
	case 90:
		return uint64(90*17 + 3)
	case 91:
		return uint64(91*17 + 3)
	case 92:
		return uint64(92*17 + 3)
	case 93:
		return uint64(93*17 + 3)
	case 94:
		return uint64(94*17 + 3)
	case 95:
		return uint64(95*17 + 3)
	case 96:
		return uint64(96*17 + 3)
	case 97:
		return uint64(97*17 + 3)
	case 98:
		return uint64(98*17 + 3)
	case 99:
		return uint64(99*17 + 3)
	case 100:
		return uint64(100*17 + 3)
	case 101:
		return uint64(101*17 + 3)
	case 102:
		return uint64(102*17 + 3)
	case 103:
		return uint64(103*17 + 3)
	case 104:
		return uint64(104*17 + 3)
	case 105:
		return uint64(105*17 + 3)
	case 106:
		return uint64(106*17 + 3)
	case 107:
		return uint64(107*17 + 3)
	case 108:
		return uint64(108*17 + 3)
	case 109:
		return uint64(109*17 + 3)
	case 110:
		return uint64(110*17 + 3)
	case 111:
		return uint64(111*17 + 3)
	case 112:
		return uint64(112*17 + 3)
	case 113:
		return uint64(113*17 + 3)
	case 114:
		return uint64(114*17 + 3)
	case 115:
		return uint64(115*17 + 3)
	case 116:
		return uint64(116*17 + 3)
	case 117:
		return uint64(117*17 + 3)
	case 118:
		return uint64(118*17 + 3)
	case 119:
		return uint64(119*17 + 3)
	case 120:
		return uint64(120*17 + 3)
	case 121:
		return uint64(121*17 + 3)
	case 122:
		return uint64(122*17 + 3)
	case 123:
		return uint64(123*17 + 3)
	case 124:
		return uint64(124*17 + 3)
	case 125:
		return uint64(125*17 + 3)
	case 126:
		return uint64(126*17 + 3)
	case 127:
		return uint64(127*17 + 3)
	case 128:
		return uint64(128*17 + 3)
	case 129:
		return uint64(129*17 + 3)
	case 130:
		return uint64(130*17 + 3)
	case 131:
		return uint64(131*17 + 3)
	case 132:
		return uint64(132*17 + 3)
	case 133:
		return uint64(133*17 + 3)
	case 134:
		return uint64(134*17 + 3)
	case 135:
		return uint64(135*17 + 3)
	case 136:
		return uint64(136*17 + 3)
	case 137:
		return uint64(137*17 + 3)
	case 138:
		return uint64(138*17 + 3)
	case 139:
		return uint64(139*17 + 3)
	case 140:
		return uint64(140*17 + 3)
	case 141:
		return uint64(141*17 + 3)
	case 142:
		return uint64(142*17 + 3)
	case 143:
		return uint64(143*17 + 3)
	case 144:
		return uint64(144*17 + 3)
	case 145:
		return uint64(145*17 + 3)
	case 146:
		return uint64(146*17 + 3)
	case 147:
		return uint64(147*17 + 3)
	case 148:
		return uint64(148*17 + 3)
	case 149:
		return uint64(149*17 + 3)
	case 150:
		return uint64(150*17 + 3)
	case 151:
		return uint64(151*17 + 3)
	case 152:
		return uint64(152*17 + 3)
	case 153:
		return uint64(153*17 + 3)
	case 154:
		return uint64(154*17 + 3)
	case 155:
		return uint64(155*17 + 3)
	case 156:
		return uint64(156*17 + 3)
	case 157:
		return uint64(157*17 + 3)
	case 158:
		return uint64(158*17 + 3)
	case 159:
		return uint64(159*17 + 3)
	case 160:
		return uint64(160*17 + 3)
	case 161:
		return uint64(161*17 + 3)
	case 162:
		return uint64(162*17 + 3)
	case 163:
		return uint64(163*17 + 3)
	case 164:
		return uint64(164*17 + 3)
	case 165:
		return uint64(165*17 + 3)
	case 166:
		return uint64(166*17 + 3)
	case 167:
		return uint64(167*17 + 3)
	case 168:
		return uint64(168*17 + 3)
	case 169:
		return uint64(169*17 + 3)
	case 170:
		return uint64(170*17 + 3)
	case 171:
		return uint64(171*17 + 3)
	case 172:
		return uint64(172*17 + 3)
	case 173:
		return uint64(173*17 + 3)
	case 174:
		return uint64(174*17 + 3)
	case 175:
		return uint64(175*17 + 3)
	case 176:
		return uint64(176*17 + 3)
	case 177:
		return uint64(177*17 + 3)
	case 178:
		return uint64(178*17 + 3)
	case 179:
		return uint64(179*17 + 3)
	case 180:
		return uint64(180*17 + 3)
	case 181:
		return uint64(181*17 + 3)
	case 182:
		return uint64(182*17 + 3)
	case 183:
		return uint64(183*17 + 3)
	case 184:
		return uint64(184*17 + 3)
	case 185:
		return uint64(185*17 + 3)
	case 186:
		return uint64(186*17 + 3)
	case 187:
		return uint64(187*17 + 3)
	case 188:
		return uint64(188*17 + 3)
	case 189:
		return uint64(189*17 + 3)
	case 190:
		return uint64(190*17 + 3)
	case 191:
		return uint64(191*17 + 3)
	case 192:
		return uint64(192*17 + 3)
	case 193:
		return uint64(193*17 + 3)
	case 194:
		return uint64(194*17 + 3)
	case 195:
		return uint64(195*17 + 3)
	case 196:
		return uint64(196*17 + 3)
	case 197:
		return uint64(197*17 + 3)
	case 198:
		return uint64(198*17 + 3)
	case 199:
		return uint64(199*17 + 3)
	case 200:
		return uint64(200*17 + 3)
	case 201:
		return uint64(201*17 + 3)
	case 202:
		return uint64(202*17 + 3)
	case 203:
		return uint64(203*17 + 3)
	case 204:
		return uint64(204*17 + 3)
	case 205:
		return uint64(205*17 + 3)
	case 206:
		return uint64(206*17 + 3)
	case 207:
		return uint64(207*17 + 3)
	case 208:
		return uint64(208*17 + 3)
	case 209:
		return uint64(209*17 + 3)
	case 210:
		return uint64(210*17 + 3)
	case 211:
		return uint64(211*17 + 3)
	case 212:
		return uint64(212*17 + 3)
	case 213:
		return uint64(213*17 + 3)
	case 214:
		return uint64(214*17 + 3)
	case 215:
		return uint64(215*17 + 3)
	case 216:
		return uint64(216*17 + 3)
	case 217:
		return uint64(217*17 + 3)
	case 218:
		return uint64(218*17 + 3)
	case 219:
		return uint64(219*17 + 3)
	case 220:
		return uint64(220*17 + 3)
	case 221:
		return uint64(221*17 + 3)
	case 222:
		return uint64(222*17 + 3)
	case 223:
		return uint64(223*17 + 3)
	case 224:
		return uint64(224*17 + 3)
	case 225:
		return uint64(225*17 + 3)
	case 226:
		return uint64(226*17 + 3)
	case 227:
		return uint64(227*17 + 3)
	case 228:
		return uint64(228*17 + 3)
	case 229:
		return uint64(229*17 + 3)
	case 230:
		return uint64(230*17 + 3)
	case 231:
		return uint64(231*17 + 3)
	case 232:
		return uint64(232*17 + 3)
	case 233:
		return uint64(233*17 + 3)
	case 234:
		return uint64(234*17 + 3)
	case 235:
		return uint64(235*17 + 3)
	case 236:
		return uint64(236*17 + 3)
	case 237:
		return uint64(237*17 + 3)
	case 238:
		return uint64(238*17 + 3)
	case 239:
		return uint64(239*17 + 3)
	case 240:
		return uint64(240*17 + 3)
	case 241:
		return uint64(241*17 + 3)
	case 242:
		return uint64(242*17 + 3)
	case 243:
		return uint64(243*17 + 3)
	case 244:
		return uint64(244*17 + 3)
	case 245:
		return uint64(245*17 + 3)
	case 246:
		return uint64(246*17 + 3)
	case 247:
		return uint64(247*17 + 3)
	case 248:
		return uint64(248*17 + 3)
	case 249:
		return uint64(249*17 + 3)
	case 250:
		return uint64(250*17 + 3)
	case 251:
		return uint64(251*17 + 3)
	case 252:
		return uint64(252*17 + 3)
	case 253:
		return uint64(253*17 + 3)
	case 254:
		return uint64(254*17 + 3)
	case 255:
		return uint64(255*17 + 3)
	case 256:
		return uint64(256*17 + 3)
	case 257:
		return uint64(257*17 + 3)
	case 258:
		return uint64(258*17 + 3)
	case 259:
		return uint64(259*17 + 3)
	case 260:
		return uint64(260*17 + 3)
	case 261:
		return uint64(261*17 + 3)
	case 262:
		return uint64(262*17 + 3)
	case 263:
		return uint64(263*17 + 3)
	case 264:
		return uint64(264*17 + 3)
	case 265:
		return uint64(265*17 + 3)
	case 266:
		return uint64(266*17 + 3)
	case 267:
		return uint64(267*17 + 3)
	case 268:
		return uint64(268*17 + 3)
	case 269:
		return uint64(269*17 + 3)
	case 270:
		return uint64(270*17 + 3)
	case 271:
		return uint64(271*17 + 3)
	case 272:
		return uint64(272*17 + 3)
	case 273:
		return uint64(273*17 + 3)
	case 274:
		return uint64(274*17 + 3)
	case 275:
		return uint64(275*17 + 3)
	case 276:
		return uint64(276*17 + 3)
	case 277:
		return uint64(277*17 + 3)
	case 278:
		return uint64(278*17 + 3)
	case 279:
		return uint64(279*17 + 3)
	case 280:
		return uint64(280*17 + 3)
	case 281:
		return uint64(281*17 + 3)
	case 282:
		return uint64(282*17 + 3)
	case 283:
		return uint64(283*17 + 3)
	case 284:
		return uint64(284*17 + 3)
	case 285:
		return uint64(285*17 + 3)
	case 286:
		return uint64(286*17 + 3)
	case 287:
		return uint64(287*17 + 3)
	case 288:
		return uint64(288*17 + 3)
	case 289:
		return uint64(289*17 + 3)
	case 290:
		return uint64(290*17 + 3)
	case 291:
		return uint64(291*17 + 3)
	case 292:
		return uint64(292*17 + 3)
	case 293:
		return uint64(293*17 + 3)
	case 294:
		return uint64(294*17 + 3)
	case 295:
		return uint64(295*17 + 3)
	case 296:
		return uint64(296*17 + 3)
	case 297:
		return uint64(297*17 + 3)
	case 298:
		return uint64(298*17 + 3)
	case 299:
		return uint64(299*17 + 3)
	case 300:
		return uint64(300*17 + 3)
	case 301:
		return uint64(301*17 + 3)
	case 302:
		return uint64(302*17 + 3)
	case 303:
		return uint64(303*17 + 3)
	case 304:
		return uint64(304*17 + 3)
	case 305:
		return uint64(305*17 + 3)
	case 306:
		return uint64(306*17 + 3)
	case 307:
		return uint64(307*17 + 3)
	case 308:
		return uint64(308*17 + 3)
	case 309:
		return uint64(309*17 + 3)
	case 310:
		return uint64(310*17 + 3)
	case 311:
		return uint64(311*17 + 3)
	case 312:
		return uint64(312*17 + 3)
	case 313:
		return uint64(313*17 + 3)
	case 314:
		return uint64(314*17 + 3)
	case 315:
		return uint64(315*17 + 3)
	case 316:
		return uint64(316*17 + 3)
	case 317:
		return uint64(317*17 + 3)
	case 318:
		return uint64(318*17 + 3)
	case 319:
		return uint64(319*17 + 3)
	case 320:
		return uint64(320*17 + 3)
	case 321:
		return uint64(321*17 + 3)
	case 322:
		return uint64(322*17 + 3)
	case 323:
		return uint64(323*17 + 3)
	case 324:
		return uint64(324*17 + 3)
	case 325:
		return uint64(325*17 + 3)
	case 326:
		return uint64(326*17 + 3)
	case 327:
		return uint64(327*17 + 3)
	case 328:
		return uint64(328*17 + 3)
	case 329:
		return uint64(329*17 + 3)
	case 330:
		return uint64(330*17 + 3)
	case 331:
		return uint64(331*17 + 3)
	case 332:
		return uint64(332*17 + 3)
	case 333:
		return uint64(333*17 + 3)
	case 334:
		return uint64(334*17 + 3)
	case 335:
		return uint64(335*17 + 3)
	case 336:
		return uint64(336*17 + 3)
	case 337:
		return uint64(337*17 + 3)
	case 338:
		return uint64(338*17 + 3)
	case 339:
		return uint64(339*17 + 3)
	case 340:
		return uint64(340*17 + 3)
	case 341:
		return uint64(341*17 + 3)
	case 342:
		return uint64(342*17 + 3)
	case 343:
		return uint64(343*17 + 3)
	case 344:
		return uint64(344*17 + 3)
	case 345:
		return uint64(345*17 + 3)
	case 346:
		return uint64(346*17 + 3)
	case 347:
		return uint64(347*17 + 3)
	case 348:
		return uint64(348*17 + 3)
	case 349:
		return uint64(349*17 + 3)
	case 350:
		return uint64(350*17 + 3)
	case 351:
		return uint64(351*17 + 3)
	case 352:
		return uint64(352*17 + 3)
	case 353:
		return uint64(353*17 + 3)
	case 354:
		return uint64(354*17 + 3)
	case 355:
		return uint64(355*17 + 3)
	case 356:
		return uint64(356*17 + 3)
	case 357:
		return uint64(357*17 + 3)
	case 358:
		return uint64(358*17 + 3)
	case 359:
		return uint64(359*17 + 3)
	case 360:
		return uint64(360*17 + 3)
	case 361:
		return uint64(361*17 + 3)
	case 362:
		return uint64(362*17 + 3)
	case 363:
		return uint64(363*17 + 3)
	case 364:
		return uint64(364*17 + 3)
	case 365:
		return uint64(365*17 + 3)
	case 366:
		return uint64(366*17 + 3)
	case 367:
		return uint64(367*17 + 3)
	case 368:
		return uint64(368*17 + 3)
	case 369:
		return uint64(369*17 + 3)
	case 370:
		return uint64(370*17 + 3)
	case 371:
		return uint64(371*17 + 3)
	case 372:
		return uint64(372*17 + 3)
	case 373:
		return uint64(373*17 + 3)
	case 374:
		return uint64(374*17 + 3)
	case 375:
		return uint64(375*17 + 3)
	case 376:
		return uint64(376*17 + 3)
	case 377:
		return uint64(377*17 + 3)
	case 378:
		return uint64(378*17 + 3)
	case 379:
		return uint64(379*17 + 3)
	case 380:
		return uint64(380*17 + 3)
	case 381:
		return uint64(381*17 + 3)
	case 382:
		return uint64(382*17 + 3)
	case 383:
		return uint64(383*17 + 3)
	case 384:
		return uint64(384*17 + 3)
	case 385:
		return uint64(385*17 + 3)
	case 386:
		return uint64(386*17 + 3)
	case 387:
		return uint64(387*17 + 3)
	case 388:
		return uint64(388*17 + 3)
	case 389:
		return uint64(389*17 + 3)
	case 390:
		return uint64(390*17 + 3)
	case 391:
		return uint64(391*17 + 3)
	case 392:
		return uint64(392*17 + 3)
	case 393:
		return uint64(393*17 + 3)
	case 394:
		return uint64(394*17 + 3)
	case 395:
		return uint64(395*17 + 3)
	case 396:
		return uint64(396*17 + 3)
	case 397:
		return uint64(397*17 + 3)
	case 398:
		return uint64(398*17 + 3)
	case 399:
		return uint64(399*17 + 3)
	case 400:
		return uint64(400*17 + 3)
	case 401:
		return uint64(401*17 + 3)
	case 402:
		return uint64(402*17 + 3)
	case 403:
		return uint64(403*17 + 3)
	case 404:
		return uint64(404*17 + 3)
	case 405:
		return uint64(405*17 + 3)
	case 406:
		return uint64(406*17 + 3)
	case 407:
		return uint64(407*17 + 3)
	case 408:
		return uint64(408*17 + 3)
	case 409:
		return uint64(409*17 + 3)
	case 410:
		return uint64(410*17 + 3)
	case 411:
		return uint64(411*17 + 3)
	case 412:
		return uint64(412*17 + 3)
	case 413:
		return uint64(413*17 + 3)
	case 414:
		return uint64(414*17 + 3)
	case 415:
		return uint64(415*17 + 3)
	case 416:
		return uint64(416*17 + 3)
	case 417:
		return uint64(417*17 + 3)
	case 418:
		return uint64(418*17 + 3)
	case 419:
		return uint64(419*17 + 3)
	case 420:
		return uint64(420*17 + 3)
	case 421:
		return uint64(421*17 + 3)
	case 422:
		return uint64(422*17 + 3)
	case 423:
		return uint64(423*17 + 3)
	case 424:
		return uint64(424*17 + 3)
	case 425:
		return uint64(425*17 + 3)
	case 426:
		return uint64(426*17 + 3)
	case 427:
		return uint64(427*17 + 3)
	case 428:
		return uint64(428*17 + 3)
	case 429:
		return uint64(429*17 + 3)
	case 430:
		return uint64(430*17 + 3)
	case 431:
		return uint64(431*17 + 3)
	case 432:
		return uint64(432*17 + 3)
	case 433:
		return uint64(433*17 + 3)
	case 434:
		return uint64(434*17 + 3)
	case 435:
		return uint64(435*17 + 3)
	case 436:
		return uint64(436*17 + 3)
	case 437:
		return uint64(437*17 + 3)
	case 438:
		return uint64(438*17 + 3)
	case 439:
		return uint64(439*17 + 3)
	case 440:
		return uint64(440*17 + 3)
	case 441:
		return uint64(441*17 + 3)
	case 442:
		return uint64(442*17 + 3)
	case 443:
		return uint64(443*17 + 3)
	case 444:
		return uint64(444*17 + 3)
	case 445:
		return uint64(445*17 + 3)
	case 446:
		return uint64(446*17 + 3)
	case 447:
		return uint64(447*17 + 3)
	case 448:
		return uint64(448*17 + 3)
	case 449:
		return uint64(449*17 + 3)
	case 450:
		return uint64(450*17 + 3)
	case 451:
		return uint64(451*17 + 3)
	case 452:
		return uint64(452*17 + 3)
	case 453:
		return uint64(453*17 + 3)
	case 454:
		return uint64(454*17 + 3)
	case 455:
		return uint64(455*17 + 3)
	case 456:
		return uint64(456*17 + 3)
	case 457:
		return uint64(457*17 + 3)
	case 458:
		return uint64(458*17 + 3)
	case 459:
		return uint64(459*17 + 3)
	case 460:
		return uint64(460*17 + 3)
	case 461:
		return uint64(461*17 + 3)
	case 462:
		return uint64(462*17 + 3)
	case 463:
		return uint64(463*17 + 3)
	case 464:
		return uint64(464*17 + 3)
	case 465:
		return uint64(465*17 + 3)
	case 466:
		return uint64(466*17 + 3)
	case 467:
		return uint64(467*17 + 3)
	case 468:
		return uint64(468*17 + 3)
	case 469:
		return uint64(469*17 + 3)
	case 470:
		return uint64(470*17 + 3)
	case 471:
		return uint64(471*17 + 3)
	case 472:
		return uint64(472*17 + 3)
	case 473:
		return uint64(473*17 + 3)
	case 474:
		return uint64(474*17 + 3)
	case 475:
		return uint64(475*17 + 3)
	case 476:
		return uint64(476*17 + 3)
	case 477:
		return uint64(477*17 + 3)
	case 478:
		return uint64(478*17 + 3)
	case 479:
		return uint64(479*17 + 3)
	case 480:
		return uint64(480*17 + 3)
	case 481:
		return uint64(481*17 + 3)
	case 482:
		return uint64(482*17 + 3)
	case 483:
		return uint64(483*17 + 3)
	case 484:
		return uint64(484*17 + 3)
	case 485:
		return uint64(485*17 + 3)
	case 486:
		return uint64(486*17 + 3)
	case 487:
		return uint64(487*17 + 3)
	case 488:
		return uint64(488*17 + 3)
	case 489:
		return uint64(489*17 + 3)
	case 490:
		return uint64(490*17 + 3)
	case 491:
		return uint64(491*17 + 3)
	case 492:
		return uint64(492*17 + 3)
	case 493:
		return uint64(493*17 + 3)
	case 494:
		return uint64(494*17 + 3)
	case 495:
		return uint64(495*17 + 3)
	case 496:
		return uint64(496*17 + 3)
	case 497:
		return uint64(497*17 + 3)
	case 498:
		return uint64(498*17 + 3)
	case 499:
		return uint64(499*17 + 3)
	case 500:
		return uint64(500*17 + 3)
	case 501:
		return uint64(501*17 + 3)
	case 502:
		return uint64(502*17 + 3)
	case 503:
		return uint64(503*17 + 3)
	case 504:
		return uint64(504*17 + 3)
	case 505:
		return uint64(505*17 + 3)
	case 506:
		return uint64(506*17 + 3)
	case 507:
		return uint64(507*17 + 3)
	case 508:
		return uint64(508*17 + 3)
	case 509:
		return uint64(509*17 + 3)
	case 510:
		return uint64(510*17 + 3)
	case 511:
		return uint64(511*17 + 3)
	case 512:
		return uint64(512*17 + 3)
	case 513:
		return uint64(513*17 + 3)
	case 514:
		return uint64(514*17 + 3)
	case 515:
		return uint64(515*17 + 3)
	case 516:
		return uint64(516*17 + 3)
	case 517:
		return uint64(517*17 + 3)
	case 518:
		return uint64(518*17 + 3)
	case 519:
		return uint64(519*17 + 3)
	case 520:
		return uint64(520*17 + 3)
	case 521:
		return uint64(521*17 + 3)
	case 522:
		return uint64(522*17 + 3)
	case 523:
		return uint64(523*17 + 3)
	case 524:
		return uint64(524*17 + 3)
	case 525:
		return uint64(525*17 + 3)
	case 526:
		return uint64(526*17 + 3)
	case 527:
		return uint64(527*17 + 3)
	case 528:
		return uint64(528*17 + 3)
	case 529:
		return uint64(529*17 + 3)
	case 530:
		return uint64(530*17 + 3)
	case 531:
		return uint64(531*17 + 3)
	case 532:
		return uint64(532*17 + 3)
	case 533:
		return uint64(533*17 + 3)
	case 534:
		return uint64(534*17 + 3)
	case 535:
		return uint64(535*17 + 3)
	case 536:
		return uint64(536*17 + 3)
	case 537:
		return uint64(537*17 + 3)
	case 538:
		return uint64(538*17 + 3)
	case 539:
		return uint64(539*17 + 3)
	case 540:
		return uint64(540*17 + 3)
	case 541:
		return uint64(541*17 + 3)
	case 542:
		return uint64(542*17 + 3)
	case 543:
		return uint64(543*17 + 3)
	case 544:
		return uint64(544*17 + 3)
	case 545:
		return uint64(545*17 + 3)
	case 546:
		return uint64(546*17 + 3)
	case 547:
		return uint64(547*17 + 3)
	case 548:
		return uint64(548*17 + 3)
	case 549:
		return uint64(549*17 + 3)
	case 550:
		return uint64(550*17 + 3)
	case 551:
		return uint64(551*17 + 3)
	case 552:
		return uint64(552*17 + 3)
	case 553:
		return uint64(553*17 + 3)
	case 554:
		return uint64(554*17 + 3)
	case 555:
		return uint64(555*17 + 3)
	case 556:
		return uint64(556*17 + 3)
	case 557:
		return uint64(557*17 + 3)
	case 558:
		return uint64(558*17 + 3)
	case 559:
		return uint64(559*17 + 3)
	case 560:
		return uint64(560*17 + 3)
	case 561:
		return uint64(561*17 + 3)
	case 562:
		return uint64(562*17 + 3)
	case 563:
		return uint64(563*17 + 3)
	case 564:
		return uint64(564*17 + 3)
	case 565:
		return uint64(565*17 + 3)
	case 566:
		return uint64(566*17 + 3)
	case 567:
		return uint64(567*17 + 3)
	case 568:
		return uint64(568*17 + 3)
	case 569:
		return uint64(569*17 + 3)
	case 570:
		return uint64(570*17 + 3)
	case 571:
		return uint64(571*17 + 3)
	case 572:
		return uint64(572*17 + 3)
	case 573:
		return uint64(573*17 + 3)
	case 574:
		return uint64(574*17 + 3)
	case 575:
		return uint64(575*17 + 3)
	case 576:
		return uint64(576*17 + 3)
	case 577:
		return uint64(577*17 + 3)
	case 578:
		return uint64(578*17 + 3)
	case 579:
		return uint64(579*17 + 3)
	case 580:
		return uint64(580*17 + 3)
	case 581:
		return uint64(581*17 + 3)
	case 582:
		return uint64(582*17 + 3)
	case 583:
		return uint64(583*17 + 3)
	case 584:
		return uint64(584*17 + 3)
	case 585:
		return uint64(585*17 + 3)
	case 586:
		return uint64(586*17 + 3)
	case 587:
		return uint64(587*17 + 3)
	case 588:
		return uint64(588*17 + 3)
	case 589:
		return uint64(589*17 + 3)
	case 590:
		return uint64(590*17 + 3)
	case 591:
		return uint64(591*17 + 3)
	case 592:
		return uint64(592*17 + 3)
	case 593:
		return uint64(593*17 + 3)
	case 594:
		return uint64(594*17 + 3)
	case 595:
		return uint64(595*17 + 3)
	case 596:
		return uint64(596*17 + 3)
	case 597:
		return uint64(597*17 + 3)
	case 598:
		return uint64(598*17 + 3)
	case 599:
		return uint64(599*17 + 3)
	case 600:
		return uint64(600*17 + 3)
	case 601:
		return uint64(601*17 + 3)
	case 602:
		return uint64(602*17 + 3)
	case 603:
		return uint64(603*17 + 3)
	case 604:
		return uint64(604*17 + 3)
	case 605:
		return uint64(605*17 + 3)
	case 606:
		return uint64(606*17 + 3)
	case 607:
		return uint64(607*17 + 3)
	case 608:
		return uint64(608*17 + 3)
	case 609:
		return uint64(609*17 + 3)
	case 610:
		return uint64(610*17 + 3)
	case 611:
		return uint64(611*17 + 3)
	case 612:
		return uint64(612*17 + 3)
	case 613:
		return uint64(613*17 + 3)
	case 614:
		return uint64(614*17 + 3)
	case 615:
		return uint64(615*17 + 3)
	case 616:
		return uint64(616*17 + 3)
	case 617:
		return uint64(617*17 + 3)
	case 618:
		return uint64(618*17 + 3)
	case 619:
		return uint64(619*17 + 3)
	case 620:
		return uint64(620*17 + 3)
	case 621:
		return uint64(621*17 + 3)
	case 622:
		return uint64(622*17 + 3)
	case 623:
		return uint64(623*17 + 3)
	case 624:
		return uint64(624*17 + 3)
	case 625:
		return uint64(625*17 + 3)
	case 626:
		return uint64(626*17 + 3)
	case 627:
		return uint64(627*17 + 3)
	case 628:
		return uint64(628*17 + 3)
	case 629:
		return uint64(629*17 + 3)
	case 630:
		return uint64(630*17 + 3)
	case 631:
		return uint64(631*17 + 3)
	case 632:
		return uint64(632*17 + 3)
	case 633:
		return uint64(633*17 + 3)
	case 634:
		return uint64(634*17 + 3)
	case 635:
		return uint64(635*17 + 3)
	case 636:
		return uint64(636*17 + 3)
	case 637:
		return uint64(637*17 + 3)
	case 638:
		return uint64(638*17 + 3)
	case 639:
		return uint64(639*17 + 3)
	case 640:
		return uint64(640*17 + 3)
	case 641:
		return uint64(641*17 + 3)
	case 642:
		return uint64(642*17 + 3)
	case 643:
		return uint64(643*17 + 3)
	case 644:
		return uint64(644*17 + 3)
	case 645:
		return uint64(645*17 + 3)
	case 646:
		return uint64(646*17 + 3)
	case 647:
		return uint64(647*17 + 3)
	case 648:
		return uint64(648*17 + 3)
	case 649:
		return uint64(649*17 + 3)
	case 650:
		return uint64(650*17 + 3)
	case 651:
		return uint64(651*17 + 3)
	case 652:
		return uint64(652*17 + 3)
	case 653:
		return uint64(653*17 + 3)
	case 654:
		return uint64(654*17 + 3)
	case 655:
		return uint64(655*17 + 3)
	case 656:
		return uint64(656*17 + 3)
	case 657:
		return uint64(657*17 + 3)
	case 658:
		return uint64(658*17 + 3)
	case 659:
		return uint64(659*17 + 3)
	case 660:
		return uint64(660*17 + 3)
	case 661:
		return uint64(661*17 + 3)
	case 662:
		return uint64(662*17 + 3)
	case 663:
		return uint64(663*17 + 3)
	case 664:
		return uint64(664*17 + 3)
	case 665:
		return uint64(665*17 + 3)
	case 666:
		return uint64(666*17 + 3)
	case 667:
		return uint64(667*17 + 3)
	case 668:
		return uint64(668*17 + 3)
	case 669:
		return uint64(669*17 + 3)
	case 670:
		return uint64(670*17 + 3)
	case 671:
		return uint64(671*17 + 3)
	case 672:
		return uint64(672*17 + 3)
	case 673:
		return uint64(673*17 + 3)
	case 674:
		return uint64(674*17 + 3)
	case 675:
		return uint64(675*17 + 3)
	case 676:
		return uint64(676*17 + 3)
	case 677:
		return uint64(677*17 + 3)
	case 678:
		return uint64(678*17 + 3)
	case 679:
		return uint64(679*17 + 3)
	case 680:
		return uint64(680*17 + 3)
	case 681:
		return uint64(681*17 + 3)
	case 682:
		return uint64(682*17 + 3)
	case 683:
		return uint64(683*17 + 3)
	case 684:
		return uint64(684*17 + 3)
	case 685:
		return uint64(685*17 + 3)
	case 686:
		return uint64(686*17 + 3)
	case 687:
		return uint64(687*17 + 3)
	case 688:
		return uint64(688*17 + 3)
	case 689:
		return uint64(689*17 + 3)
	case 690:
		return uint64(690*17 + 3)
	case 691:
		return uint64(691*17 + 3)
	case 692:
		return uint64(692*17 + 3)
	case 693:
		return uint64(693*17 + 3)
	case 694:
		return uint64(694*17 + 3)
	case 695:
		return uint64(695*17 + 3)
	case 696:
		return uint64(696*17 + 3)
	case 697:
		return uint64(697*17 + 3)
	case 698:
		return uint64(698*17 + 3)
	case 699:
		return uint64(699*17 + 3)
	case 700:
		return uint64(700*17 + 3)
	case 701:
		return uint64(701*17 + 3)
	case 702:
		return uint64(702*17 + 3)
	case 703:
		return uint64(703*17 + 3)
	case 704:
		return uint64(704*17 + 3)
	case 705:
		return uint64(705*17 + 3)
	case 706:
		return uint64(706*17 + 3)
	case 707:
		return uint64(707*17 + 3)
	case 708:
		return uint64(708*17 + 3)
	case 709:
		return uint64(709*17 + 3)
	case 710:
		return uint64(710*17 + 3)
	case 711:
		return uint64(711*17 + 3)
	case 712:
		return uint64(712*17 + 3)
	case 713:
		return uint64(713*17 + 3)
	case 714:
		return uint64(714*17 + 3)
	case 715:
		return uint64(715*17 + 3)
	case 716:
		return uint64(716*17 + 3)
	case 717:
		return uint64(717*17 + 3)
	case 718:
		return uint64(718*17 + 3)
	case 719:
		return uint64(719*17 + 3)
	case 720:
		return uint64(720*17 + 3)
	case 721:
		return uint64(721*17 + 3)
	case 722:
		return uint64(722*17 + 3)
	case 723:
		return uint64(723*17 + 3)
	case 724:
		return uint64(724*17 + 3)
	case 725:
		return uint64(725*17 + 3)
	case 726:
		return uint64(726*17 + 3)
	case 727:
		return uint64(727*17 + 3)
	case 728:
		return uint64(728*17 + 3)
	case 729:
		return uint64(729*17 + 3)
	case 730:
		return uint64(730*17 + 3)
	case 731:
		return uint64(731*17 + 3)
	case 732:
		return uint64(732*17 + 3)
	case 733:
		return uint64(733*17 + 3)
	case 734:
		return uint64(734*17 + 3)
	case 735:
		return uint64(735*17 + 3)
	case 736:
		return uint64(736*17 + 3)
	case 737:
		return uint64(737*17 + 3)
	case 738:
		return uint64(738*17 + 3)
	case 739:
		return uint64(739*17 + 3)
	case 740:
		return uint64(740*17 + 3)
	case 741:
		return uint64(741*17 + 3)
	case 742:
		return uint64(742*17 + 3)
	case 743:
		return uint64(743*17 + 3)
	case 744:
		return uint64(744*17 + 3)
	case 745:
		return uint64(745*17 + 3)
	case 746:
		return uint64(746*17 + 3)
	case 747:
		return uint64(747*17 + 3)
	case 748:
		return uint64(748*17 + 3)
	case 749:
		return uint64(749*17 + 3)
	case 750:
		return uint64(750*17 + 3)
	case 751:
		return uint64(751*17 + 3)
	case 752:
		return uint64(752*17 + 3)
	case 753:
		return uint64(753*17 + 3)
	case 754:
		return uint64(754*17 + 3)
	case 755:
		return uint64(755*17 + 3)
	case 756:
		return uint64(756*17 + 3)
	case 757:
		return uint64(757*17 + 3)
	case 758:
		return uint64(758*17 + 3)
	case 759:
		return uint64(759*17 + 3)
	case 760:
		return uint64(760*17 + 3)
	case 761:
		return uint64(761*17 + 3)
	case 762:
		return uint64(762*17 + 3)
	case 763:
		return uint64(763*17 + 3)
	case 764:
		return uint64(764*17 + 3)
	case 765:
		return uint64(765*17 + 3)
	case 766:
		return uint64(766*17 + 3)
	case 767:
		return uint64(767*17 + 3)
	case 768:
		return uint64(768*17 + 3)
	case 769:
		return uint64(769*17 + 3)
	case 770:
		return uint64(770*17 + 3)
	case 771:
		return uint64(771*17 + 3)
	case 772:
		return uint64(772*17 + 3)
	case 773:
		return uint64(773*17 + 3)
	case 774:
		return uint64(774*17 + 3)
	case 775:
		return uint64(775*17 + 3)
	case 776:
		return uint64(776*17 + 3)
	case 777:
		return uint64(777*17 + 3)
	case 778:
		return uint64(778*17 + 3)
	case 779:
		return uint64(779*17 + 3)
	case 780:
		return uint64(780*17 + 3)
	case 781:
		return uint64(781*17 + 3)
	case 782:
		return uint64(782*17 + 3)
	case 783:
		return uint64(783*17 + 3)
	case 784:
		return uint64(784*17 + 3)
	case 785:
		return uint64(785*17 + 3)
	case 786:
		return uint64(786*17 + 3)
	case 787:
		return uint64(787*17 + 3)
	case 788:
		return uint64(788*17 + 3)
	case 789:
		return uint64(789*17 + 3)
	case 790:
		return uint64(790*17 + 3)
	case 791:
		return uint64(791*17 + 3)
	case 792:
		return uint64(792*17 + 3)
	case 793:
		return uint64(793*17 + 3)
	case 794:
		return uint64(794*17 + 3)
	case 795:
		return uint64(795*17 + 3)
	case 796:
		return uint64(796*17 + 3)
	case 797:
		return uint64(797*17 + 3)
	case 798:
		return uint64(798*17 + 3)
	case 799:
		return uint64(799*17 + 3)
	case 800:
		return uint64(800*17 + 3)
	case 801:
		return uint64(801*17 + 3)
	case 802:
		return uint64(802*17 + 3)
	case 803:
		return uint64(803*17 + 3)
	case 804:
		return uint64(804*17 + 3)
	case 805:
		return uint64(805*17 + 3)
	case 806:
		return uint64(806*17 + 3)
	case 807:
		return uint64(807*17 + 3)
	case 808:
		return uint64(808*17 + 3)
	case 809:
		return uint64(809*17 + 3)
	case 810:
		return uint64(810*17 + 3)
	case 811:
		return uint64(811*17 + 3)
	case 812:
		return uint64(812*17 + 3)
	case 813:
		return uint64(813*17 + 3)
	case 814:
		return uint64(814*17 + 3)
	case 815:
		return uint64(815*17 + 3)
	case 816:
		return uint64(816*17 + 3)
	case 817:
		return uint64(817*17 + 3)
	case 818:
		return uint64(818*17 + 3)
	case 819:
		return uint64(819*17 + 3)
	case 820:
		return uint64(820*17 + 3)
	case 821:
		return uint64(821*17 + 3)
	case 822:
		return uint64(822*17 + 3)
	case 823:
		return uint64(823*17 + 3)
	case 824:
		return uint64(824*17 + 3)
	case 825:
		return uint64(825*17 + 3)
	case 826:
		return uint64(826*17 + 3)
	case 827:
		return uint64(827*17 + 3)
	case 828:
		return uint64(828*17 + 3)
	case 829:
		return uint64(829*17 + 3)
	case 830:
		return uint64(830*17 + 3)
	case 831:
		return uint64(831*17 + 3)
	case 832:
		return uint64(832*17 + 3)
	case 833:
		return uint64(833*17 + 3)
	case 834:
		return uint64(834*17 + 3)
	case 835:
		return uint64(835*17 + 3)
	case 836:
		return uint64(836*17 + 3)
	case 837:
		return uint64(837*17 + 3)
	case 838:
		return uint64(838*17 + 3)
	case 839:
		return uint64(839*17 + 3)
	case 840:
		return uint64(840*17 + 3)
	case 841:
		return uint64(841*17 + 3)
	case 842:
		return uint64(842*17 + 3)
	case 843:
		return uint64(843*17 + 3)
	case 844:
		return uint64(844*17 + 3)
	case 845:
		return uint64(845*17 + 3)
	case 846:
		return uint64(846*17 + 3)
	case 847:
		return uint64(847*17 + 3)
	case 848:
		return uint64(848*17 + 3)
	case 849:
		return uint64(849*17 + 3)
	case 850:
		return uint64(850*17 + 3)
	case 851:
		return uint64(851*17 + 3)
	case 852:
		return uint64(852*17 + 3)
	case 853:
		return uint64(853*17 + 3)
	case 854:
		return uint64(854*17 + 3)
	case 855:
		return uint64(855*17 + 3)
	case 856:
		return uint64(856*17 + 3)
	case 857:
		return uint64(857*17 + 3)
	case 858:
		return uint64(858*17 + 3)
	case 859:
		return uint64(859*17 + 3)
	case 860:
		return uint64(860*17 + 3)
	case 861:
		return uint64(861*17 + 3)
	case 862:
		return uint64(862*17 + 3)
	case 863:
		return uint64(863*17 + 3)
	case 864:
		return uint64(864*17 + 3)
	case 865:
		return uint64(865*17 + 3)
	case 866:
		return uint64(866*17 + 3)
	case 867:
		return uint64(867*17 + 3)
	case 868:
		return uint64(868*17 + 3)
	case 869:
		return uint64(869*17 + 3)
	case 870:
		return uint64(870*17 + 3)
	case 871:
		return uint64(871*17 + 3)
	case 872:
		return uint64(872*17 + 3)
	case 873:
		return uint64(873*17 + 3)
	case 874:
		return uint64(874*17 + 3)
	case 875:
		return uint64(875*17 + 3)
	case 876:
		return uint64(876*17 + 3)
	case 877:
		return uint64(877*17 + 3)
	case 878:
		return uint64(878*17 + 3)
	case 879:
		return uint64(879*17 + 3)
	case 880:
		return uint64(880*17 + 3)
	case 881:
		return uint64(881*17 + 3)
	case 882:
		return uint64(882*17 + 3)
	case 883:
		return uint64(883*17 + 3)
	case 884:
		return uint64(884*17 + 3)
	case 885:
		return uint64(885*17 + 3)
	case 886:
		return uint64(886*17 + 3)
	case 887:
		return uint64(887*17 + 3)
	case 888:
		return uint64(888*17 + 3)
	case 889:
		return uint64(889*17 + 3)
	case 890:
		return uint64(890*17 + 3)
	case 891:
		return uint64(891*17 + 3)
	case 892:
		return uint64(892*17 + 3)
	case 893:
		return uint64(893*17 + 3)
	case 894:
		return uint64(894*17 + 3)
	case 895:
		return uint64(895*17 + 3)
	case 896:
		return uint64(896*17 + 3)
	case 897:
		return uint64(897*17 + 3)
	case 898:
		return uint64(898*17 + 3)
	case 899:
		return uint64(899*17 + 3)
	case 900:
		return uint64(900*17 + 3)
	case 901:
		return uint64(901*17 + 3)
	case 902:
		return uint64(902*17 + 3)
	case 903:
		return uint64(903*17 + 3)
	case 904:
		return uint64(904*17 + 3)
	case 905:
		return uint64(905*17 + 3)
	case 906:
		return uint64(906*17 + 3)
	case 907:
		return uint64(907*17 + 3)
	case 908:
		return uint64(908*17 + 3)
	case 909:
		return uint64(909*17 + 3)
	case 910:
		return uint64(910*17 + 3)
	case 911:
		return uint64(911*17 + 3)
	case 912:
		return uint64(912*17 + 3)
	case 913:
		return uint64(913*17 + 3)
	case 914:
		return uint64(914*17 + 3)
	case 915:
		return uint64(915*17 + 3)
	case 916:
		return uint64(916*17 + 3)
	case 917:
		return uint64(917*17 + 3)
	case 918:
		return uint64(918*17 + 3)
	case 919:
		return uint64(919*17 + 3)
	case 920:
		return uint64(920*17 + 3)
	case 921:
		return uint64(921*17 + 3)
	case 922:
		return uint64(922*17 + 3)
	case 923:
		return uint64(923*17 + 3)
	case 924:
		return uint64(924*17 + 3)
	case 925:
		return uint64(925*17 + 3)
	case 926:
		return uint64(926*17 + 3)
	case 927:
		return uint64(927*17 + 3)
	case 928:
		return uint64(928*17 + 3)
	case 929:
		return uint64(929*17 + 3)
	case 930:
		return uint64(930*17 + 3)
	case 931:
		return uint64(931*17 + 3)
	case 932:
		return uint64(932*17 + 3)
	case 933:
		return uint64(933*17 + 3)
	case 934:
		return uint64(934*17 + 3)
	case 935:
		return uint64(935*17 + 3)
	case 936:
		return uint64(936*17 + 3)
	case 937:
		return uint64(937*17 + 3)
	case 938:
		return uint64(938*17 + 3)
	case 939:
		return uint64(939*17 + 3)
	case 940:
		return uint64(940*17 + 3)
	case 941:
		return uint64(941*17 + 3)
	case 942:
		return uint64(942*17 + 3)
	case 943:
		return uint64(943*17 + 3)
	case 944:
		return uint64(944*17 + 3)
	case 945:
		return uint64(945*17 + 3)
	case 946:
		return uint64(946*17 + 3)
	case 947:
		return uint64(947*17 + 3)
	case 948:
		return uint64(948*17 + 3)
	case 949:
		return uint64(949*17 + 3)
	case 950:
		return uint64(950*17 + 3)
	case 951:
		return uint64(951*17 + 3)
	case 952:
		return uint64(952*17 + 3)
	case 953:
		return uint64(953*17 + 3)
	case 954:
		return uint64(954*17 + 3)
	case 955:
		return uint64(955*17 + 3)
	case 956:
		return uint64(956*17 + 3)
	case 957:
		return uint64(957*17 + 3)
	case 958:
		return uint64(958*17 + 3)
	case 959:
		return uint64(959*17 + 3)
	case 960:
		return uint64(960*17 + 3)
	case 961:
		return uint64(961*17 + 3)
	case 962:
		return uint64(962*17 + 3)
	case 963:
		return uint64(963*17 + 3)
	case 964:
		return uint64(964*17 + 3)
	case 965:
		return uint64(965*17 + 3)
	case 966:
		return uint64(966*17 + 3)
	case 967:
		return uint64(967*17 + 3)
	case 968:
		return uint64(968*17 + 3)
	case 969:
		return uint64(969*17 + 3)
	case 970:
		return uint64(970*17 + 3)
	case 971:
		return uint64(971*17 + 3)
	case 972:
		return uint64(972*17 + 3)
	case 973:
		return uint64(973*17 + 3)
	case 974:
		return uint64(974*17 + 3)
	case 975:
		return uint64(975*17 + 3)
	case 976:
		return uint64(976*17 + 3)
	case 977:
		return uint64(977*17 + 3)
	case 978:
		return uint64(978*17 + 3)
	case 979:
		return uint64(979*17 + 3)
	case 980:
		return uint64(980*17 + 3)
	case 981:
		return uint64(981*17 + 3)
	case 982:
		return uint64(982*17 + 3)
	case 983:
		return uint64(983*17 + 3)
	case 984:
		return uint64(984*17 + 3)
	case 985:
		return uint64(985*17 + 3)
	case 986:
		return uint64(986*17 + 3)
	case 987:
		return uint64(987*17 + 3)
	case 988:
		return uint64(988*17 + 3)
	case 989:
		return uint64(989*17 + 3)
	case 990:
		return uint64(990*17 + 3)
	case 991:
		return uint64(991*17 + 3)
	case 992:
		return uint64(992*17 + 3)
	case 993:
		return uint64(993*17 + 3)
	case 994:
		return uint64(994*17 + 3)
	case 995:
		return uint64(995*17 + 3)
	case 996:
		return uint64(996*17 + 3)
	case 997:
		return uint64(997*17 + 3)
	case 998:
		return uint64(998*17 + 3)
	case 999:
		return uint64(999*17 + 3)
	case 1000:
		return uint64(1000*17 + 3)
	case 1001:
		return uint64(1001*17 + 3)
	case 1002:
		return uint64(1002*17 + 3)
	case 1003:
		return uint64(1003*17 + 3)
	case 1004:
		return uint64(1004*17 + 3)
	case 1005:
		return uint64(1005*17 + 3)
	case 1006:
		return uint64(1006*17 + 3)
	case 1007:
		return uint64(1007*17 + 3)
	case 1008:
		return uint64(1008*17 + 3)
	case 1009:
		return uint64(1009*17 + 3)
	case 1010:
		return uint64(1010*17 + 3)
	case 1011:
		return uint64(1011*17 + 3)
	case 1012:
		return uint64(1012*17 + 3)
	case 1013:
		return uint64(1013*17 + 3)
	case 1014:
		return uint64(1014*17 + 3)
	case 1015:
		return uint64(1015*17 + 3)
	case 1016:
		return uint64(1016*17 + 3)
	case 1017:
		return uint64(1017*17 + 3)
	case 1018:
		return uint64(1018*17 + 3)
	case 1019:
		return uint64(1019*17 + 3)
	case 1020:
		return uint64(1020*17 + 3)
	case 1021:
		return uint64(1021*17 + 3)
	case 1022:
		return uint64(1022*17 + 3)
	case 1023:
		return uint64(1023*17 + 3)
	default:
		return 0
	}
}

func dispatch() uint64 {
	x := uint64(0x9e3779b9)
	var sum uint64
	for i := 0; i < 200000; i++ {
		x = (x*1664525 + 1013904223) % 4294967296
		sum += dispatchOne((x / 4194304) % 1024)
	}
	return sum
}
func tail(n int, acc uint64) uint64 {
	if n == 0 {
		return acc
	}
	return tail(n-1, acc+1)
}
func run(name, fixtures string) uint64 {
	switch name {
	case "ackermann":
		var sum uint64
		for i := 0; i < 100; i++ {
			sum += ack(3, 8)
		}
		return sum
	case "collatz":
		return collatz()
	case "tak":
		var sum uint64
		for i := 0; i < 100; i++ {
			sum += uint64(tak(12, 6, 0))
		}
		return sum
	case "hofstadter_q":
		return hofq()
	case "brainfuck_mandel":
		return brainfuck(fixtures+"/mandel.b", false)
	case "game_of_life":
		return life()
	case "langtons_ant":
		return ant()
	case "leibniz_pi":
		return leibniz()
	case "forth_interpreter":
		return forth()
	case "allocation_storm":
		return allocstorm()
	case "linked_list_churn":
		return linked()
	case "branch_torture":
		return branch()
	case "integer_overflow":
		return overflow()
	case "quine_self_print":
		return brainfuck(fixtures+"/quine505.b", true)
	case "huge_dispatch":
		return dispatch()
	case "tail_call_loop":
		return tail(6000, 0)
	default:
		return 0
	}
}
func main() {
	if len(os.Args) < 2 {
		os.Exit(2)
	}
	fixtures := "benchmarks/quirky/fixtures"
	if len(os.Args) > 2 {
		fixtures = os.Args[2]
	}
	fmt.Printf("checksum=%d\n", run(os.Args[1], fixtures))
}

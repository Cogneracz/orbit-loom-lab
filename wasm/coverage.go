package wasm

import (
	"math"
	"math/big"
	"sort"
)

type disk struct {
	x, y, radius float64
}

type point struct {
	x, y float64
}

type arcEvent struct {
	angle float64
	point point
}

func exact(value float64) *big.Float {
	return new(big.Float).SetPrec(256).SetFloat64(value)
}

func add(a, b *big.Float) *big.Float {
	return new(big.Float).SetPrec(256).Add(a, b)
}

func sub(a, b *big.Float) *big.Float {
	return new(big.Float).SetPrec(256).Sub(a, b)
}

func mul(a, b *big.Float) *big.Float {
	return new(big.Float).SetPrec(256).Mul(a, b)
}

func quotient(a, b *big.Float) *big.Float {
	return new(big.Float).SetPrec(256).Quo(a, b)
}

func square(a *big.Float) *big.Float {
	return mul(a, a)
}

func rational(value float64) *big.Rat {
	return new(big.Rat).SetFloat64(value)
}

func rationalSquare(value *big.Rat) *big.Rat {
	return new(big.Rat).Mul(value, value)
}

func distanceSquared(a, b disk) *big.Rat {
	dx := new(big.Rat).Sub(rational(a.x), rational(b.x))
	dy := new(big.Rat).Sub(rational(a.y), rational(b.y))
	return new(big.Rat).Add(rationalSquare(dx), rationalSquare(dy))
}

func positiveOverlap(a, b disk) bool {
	radius := new(big.Rat).Add(rational(a.radius), rational(b.radius))
	return distanceSquared(a, b).Cmp(rationalSquare(radius)) < 0
}

func crossings(a, b disk) (point, point) {
	dx := sub(exact(b.x), exact(a.x))
	dy := sub(exact(b.y), exact(a.y))
	d2 := add(square(dx), square(dy))
	d := new(big.Float).SetPrec(256).Sqrt(d2)
	ra, rb := exact(a.radius), exact(b.radius)
	along := quotient(add(sub(square(ra), square(rb)), d2), mul(exact(2), d))
	height := new(big.Float).SetPrec(256).Sqrt(sub(square(ra), square(along)))
	fraction := quotient(along, d)
	perpendicular := quotient(height, d)
	baseX := add(exact(a.x), mul(fraction, dx))
	baseY := add(exact(a.y), mul(fraction, dy))
	offsetX := mul(perpendicular, dy)
	offsetY := mul(perpendicular, dx)
	x1, _ := sub(baseX, offsetX).Float64()
	y1, _ := add(baseY, offsetY).Float64()
	x2, _ := add(baseX, offsetX).Float64()
	y2, _ := sub(baseY, offsetY).Float64()
	return point{x1, y1}, point{x2, y2}
}

func angle(circle disk, p point) float64 {
	value := math.Atan2(p.y-circle.y, p.x-circle.x)
	if value < 0 {
		value += 2 * math.Pi
	}
	return value
}

func segment(theta float64) float64 {
	if theta >= 0.5 {
		return theta - math.Sin(theta)
	}
	term := theta * theta * theta / 6
	sum := term
	for n := 5; n <= 17; n += 2 {
		term *= -theta * theta / float64(n*(n-1))
		sum += term
	}
	return sum
}

func arcWithin(circle, other disk, start, end point, theta, middle float64) bool {
	// Normalize the endpoint bisector before adding a large circle center.
	x := add(sub(exact(start.x), exact(circle.x)), sub(exact(end.x), exact(circle.x)))
	y := add(sub(exact(start.y), exact(circle.y)), sub(exact(end.y), exact(circle.y)))
	length := new(big.Float).SetPrec(256).Sqrt(add(square(x), square(y)))
	if length.Sign() == 0 || math.Abs(theta-math.Pi) < 1e-8 {
		x, y = exact(math.Cos(middle)), exact(math.Sin(middle))
	} else {
		x, y = quotient(x, length), quotient(y, length)
		if theta > math.Pi {
			x.Neg(x)
			y.Neg(y)
		}
	}
	dx := sub(exact(circle.x), exact(other.x))
	dy := sub(exact(circle.y), exact(other.y))
	radius := exact(circle.radius)
	distance := add(square(dx), square(dy))
	distance = add(distance, sub(square(radius), square(exact(other.radius))))
	distance = add(distance, mul(mul(exact(2), radius), add(mul(dx, x), mul(dy, y))))
	return distance.Sign() <= 0
}

func intersectionArea(input []disk) float64 {
	circles := append([]disk(nil), input...)
	for i := 0; i < len(circles); i++ {
		for j := i + 1; j < len(circles); j++ {
			a, b := circles[i], circles[j]
			d2 := distanceSquared(a, b)
			if d2.Cmp(rationalSquare(new(big.Rat).Add(rational(a.radius), rational(b.radius)))) >= 0 {
				return 0
			}
			if d2.Cmp(rationalSquare(new(big.Rat).Sub(rational(a.radius), rational(b.radius)))) <= 0 {
				remove := i
				if a.radius < b.radius {
					remove = j
				}
				circles = append(circles[:remove], circles[remove+1:]...)
				i = -1
				break
			}
		}
	}
	if len(circles) == 1 {
		return math.Pi * circles[0].radius * circles[0].radius
	}
	events := make([][]arcEvent, len(circles))
	for i := range circles {
		for j := i + 1; j < len(circles); j++ {
			first, second := crossings(circles[i], circles[j])
			for _, p := range []point{first, second} {
				events[i] = append(events[i], arcEvent{angle(circles[i], p), p})
				events[j] = append(events[j], arcEvent{angle(circles[j], p), p})
			}
		}
	}
	area := 0.0
	for i, circle := range circles {
		sort.Slice(events[i], func(a, b int) bool { return events[i][a].angle < events[i][b].angle })
		for j, start := range events[i] {
			end := events[i][(j+1)%len(events[i])]
			theta := end.angle - start.angle
			if j == len(events[i])-1 {
				theta += 2 * math.Pi
			}
			if theta <= 0 {
				continue
			}
			middle := start.angle + theta/2
			inside := true
			for k, other := range circles {
				if k != i && !arcWithin(circle, other, start.point, end.point, theta, middle) {
					inside = false
					break
				}
			}
			if inside {
				area += (start.point.x*end.point.y - start.point.y*end.point.x + circle.radius*circle.radius*segment(theta)) / 2
			}
		}
	}
	return math.Max(0, area)
}

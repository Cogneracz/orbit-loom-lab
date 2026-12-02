package main

import (
	"math"
	"testing"
)

func fixture(time float64) Request {
	return Request{Time: time, Orbits: []Orbit{
		{Axis: 3, Period: 12, Epoch: 0, Impact: 0.12, Radius: 0.22},
		{Axis: 4, Period: 18, Epoch: 0.2, Impact: 0.20, Radius: 0.15},
	}}
}

// Covers REQ-003, REQ-005, AC-004, AC-006.
func TestCrossingClearAndRepeatability(t *testing.T) {
	crossing, err := Compute(fixture(0))
	if err != nil || crossing.Planets[0].State != "crossing" || crossing.Light >= 100 {
		t.Fatalf("crossing: %+v %v", crossing, err)
	}
	clear, err := Compute(fixture(3))
	if err != nil || clear.Planets[0].State != "clear" || clear.Planets[1].State != "clear" || clear.Light != 100 {
		t.Fatalf("clear: %+v %v", clear, err)
	}
	again, _ := Compute(fixture(0))
	if again.Light != crossing.Light || again.Planets[0] != crossing.Planets[0] {
		t.Fatal("scene changed across identical requests")
	}
}

// Covers REQ-005, AC-006.
func TestIdenticalForegroundDisksCountOnce(t *testing.T) {
	orbit := Orbit{Axis: 3, Period: 12, Epoch: 0, Impact: 0, Radius: 0.2}
	scene, err := Compute(Request{Time: 0, Orbits: []Orbit{orbit, orbit}})
	if err != nil || math.Abs(scene.Light-96) > 0.001 {
		t.Fatalf("union coverage: %+v %v", scene, err)
	}
}

// Covers REQ-005: the stellar strip between two large foreground disks is visible.
func TestLargeDiskThinGap(t *testing.T) {
	left := Orbit{Axis: 800000.000024, Period: 12, Epoch: 0, Radius: 400000}
	right := Orbit{Axis: 800000.000024, Period: 12, Epoch: 2, Radius: 400000}
	scene, err := Compute(Request{Time: 1, Orbits: []Orbit{left, right}})
	if err != nil {
		t.Fatal(err)
	}
	h := math.Abs(scene.Planets[0].X) - left.Radius
	lower := 100 * 2 * (h*math.Sqrt(1-h*h) + math.Asin(h)) / math.Pi
	if h <= 0 || scene.Light < lower-0.001 {
		t.Fatalf("thin gap light %.9f below independent strip bound %.9f", scene.Light, lower)
	}
}

func TestNearlyCoincidentLargeDisksKeepHalfLight(t *testing.T) {
	first := Orbit{Axis: 800000, Period: 12, Epoch: 0, Radius: 400000}
	second := Orbit{Axis: 800000.0000000002, Period: 12, Epoch: 0, Radius: 400000}
	scene, err := Compute(Request{Time: 1, Orbits: []Orbit{first, second}})
	if err != nil || math.Abs(scene.Light-50) > 0.001 {
		t.Fatalf("nearly coincident coverage: %+v %v", scene, err)
	}
}

func overlap(r1, r2, distance float64) float64 {
	if distance >= r1+r2 {
		return 0
	}
	if distance <= math.Abs(r1-r2) {
		return math.Pi * math.Min(r1, r2) * math.Min(r1, r2)
	}
	a := r1 * r1 * math.Acos((distance*distance+r1*r1-r2*r2)/(2*distance*r1))
	b := r2 * r2 * math.Acos((distance*distance+r2*r2-r1*r1)/(2*distance*r2))
	c := 0.5 * math.Sqrt((-distance+r1+r2)*(distance+r1-r2)*(distance-r1+r2)*(distance+r1+r2))
	return a + b - c
}

// Covers REQ-005, AC-006. Expected areas use the independent circle-lens formula.
func TestUnionFixturesAgainstAnalyticArea(t *testing.T) {
	cases := []struct {
		name          string
		first, second Orbit
		area          float64
	}{
		{"contained", Orbit{3, 12, 0, 0, 0.3}, Orbit{3, 12, 0, 0, 0.1}, math.Pi * 0.3 * 0.3},
		{"disjoint", Orbit{3, 12, 0, -0.5, 0.2}, Orbit{3, 12, 0, 0.5, 0.2}, 2 * math.Pi * 0.2 * 0.2},
		{"overlap", Orbit{3, 12, 0, 0, 0.2}, Orbit{3, 12, 0, 0.2, 0.2}, 2*math.Pi*0.2*0.2 - overlap(0.2, 0.2, 0.2)},
		{"star edge", Orbit{3, 12, 0, 0.9, 0.2}, Orbit{3, 12, 0, 2, 0.1}, overlap(1, 0.2, 0.9)},
		{"covering", Orbit{3, 12, 0, 0, 2}, Orbit{3, 12, 0, 3, 0.1}, math.Pi},
	}
	for _, item := range cases {
		t.Run(item.name, func(t *testing.T) {
			scene, err := Compute(Request{Time: 0, Orbits: []Orbit{item.first, item.second}})
			expected := 100 * (1 - item.area/math.Pi)
			if err != nil || math.Abs(scene.Light-expected) > 0.001 || scene.Light < 0 || scene.Light > 100 {
				t.Fatalf("got %v, want %v: %v", scene.Light, expected, err)
			}
		})
	}
}

// Covers REQ-003, REQ-005, AC-004, AC-006. Three unit disks have equilateral centers.
func TestTripleDiskCoverageAgainstAnalyticArea(t *testing.T) {
	near := math.Sqrt(3) - 0.0001
	theta := 2*math.Acos(near/2) - math.Pi/3
	chord := 2 * math.Sin(theta/2)
	// The triple intersection is a triangle plus three unit-circle segments.
	triple := math.Sqrt(3)*chord*chord/4 + 3*(theta-math.Sin(theta))/2
	boundary := math.Sqrt(3)
	outside := boundary + 0.0001
	grazing := 2 - 0.0001
	cases := []struct {
		name          string
		first, second Orbit
		light         float64
	}{
		{"shared overlap clipped by star", Orbit{2, 12, 0, 0, 1}, Orbit{1, 12, 0, 1, 1}, 100 * (1.0/6 + math.Sqrt(3)/(2*math.Pi))},
		{"pairwise overlap outside star", Orbit{3.6, 12, 0, 0, 1}, Orbit{1.8, 12, 0, 1.8, 1}, 100 * (1 - 2*overlap(1, 1, 1.8)/math.Pi)},
		{"shrinking triple intersection", Orbit{2 * near, 12, 0, 0, 1}, Orbit{near, 12, 0, near, 1}, 100 * (1 - (2*overlap(1, 1, near)-triple)/math.Pi)},
		{"triple intersection at one point", Orbit{2 * boundary, 12, 0, 0, 1}, Orbit{boundary, 12, 0, boundary, 1}, 100 * (1 - 2*overlap(1, 1, boundary)/math.Pi)},
		{"just outside triple intersection", Orbit{2 * outside, 12, 0, 0, 1}, Orbit{outside, 12, 0, outside, 1}, 100 * (1 - 2*overlap(1, 1, outside)/math.Pi)},
		{"near external tangency", Orbit{2 * grazing, 12, 0, 0, 1}, Orbit{grazing, 12, 0, grazing, 1}, 100 * (1 - 2*overlap(1, 1, grazing)/math.Pi)},
	}
	for _, item := range cases {
		t.Run(item.name, func(t *testing.T) {
			request := Request{Time: 1, Orbits: []Orbit{item.first, item.second}}
			scene, err := Compute(request)
			if err != nil {
				t.Fatal(err)
			}
			if math.IsNaN(scene.Light) || math.IsInf(scene.Light, 0) || scene.Light < 0 || scene.Light > 100 || math.Abs(scene.Light-item.light) > 0.001 {
				t.Fatalf("got %v, want %v within 0.001 percentage point", scene.Light, item.light)
			}
			if scene.Planets[0].State != "crossing" || scene.Planets[1].State != "crossing" {
				t.Fatalf("expected two foreground crossings: %+v", scene.Planets)
			}
			again, err := Compute(request)
			if err != nil || again.Light != scene.Light || again.Planets[0] != scene.Planets[0] || again.Planets[1] != scene.Planets[1] {
				t.Fatalf("repeated scene differs: %+v %v", again, err)
			}
			reversed, err := Compute(Request{Time: 1, Orbits: []Orbit{item.second, item.first}})
			if err != nil || reversed.Light != scene.Light || reversed.Planets[0] != scene.Planets[1] || reversed.Planets[1] != scene.Planets[0] {
				t.Fatalf("planet order changed the result: %+v %v", reversed, err)
			}
		})
	}
}

// Covers REQ-005, AC-006.
func TestBehindAndTangentAreClear(t *testing.T) {
	orbit := Orbit{Axis: 3, Period: 12, Epoch: 0, Impact: 0, Radius: 0.2}
	behind, _ := Compute(Request{Time: 6, Orbits: []Orbit{orbit, orbit}})
	if behind.Light != 100 || behind.Planets[0].State != "clear" {
		t.Fatalf("behind: %+v", behind)
	}
	tangent := Orbit{Axis: 1.25, Period: 12, Epoch: -3, Impact: 0, Radius: 0.25}
	scene, _ := Compute(Request{Time: 0, Orbits: []Orbit{tangent, tangent}})
	if scene.Light != 100 || scene.Planets[0].State != "clear" {
		t.Fatalf("tangent: %+v", scene)
	}
}

func TestTinyBoundaryCrossingAndExternalSeparation(t *testing.T) {
	cases := []struct {
		name, state string
		impact      float64
	}{
		{"boundary overlap", "crossing", 1},
		{"external tangent", "clear", 1.25},
		{"separated", "clear", 1.5},
	}
	for _, item := range cases {
		t.Run(item.name, func(t *testing.T) {
			radius := 1e-17
			if item.impact > 1 {
				radius = 0.25
			}
			orbit := Orbit{Axis: 3, Period: 12, Impact: item.impact, Radius: radius}
			scene, err := Compute(Request{Orbits: []Orbit{orbit, orbit}})
			if err != nil || scene.Planets[0].State != item.state || scene.Light != 100 {
				t.Fatalf("state: %+v %v", scene, err)
			}
		})
	}
}

func TestNearlyCoincidentSmallDisks(t *testing.T) {
	for _, separation := range []float64{1e-17, -1e-17, 1e-16, 1e-15} {
		for _, horizontal := range []bool{false, true} {
			first := Orbit{Axis: 3, Period: 12, Radius: 0.2}
			second := first
			if horizontal {
				second.Epoch = -separation * 2 / math.Pi
			} else {
				second.Impact = separation
			}
			scene, err := Compute(Request{Orbits: []Orbit{first, second}})
			if err != nil || math.Abs(scene.Light-96) > 0.001 {
				t.Fatalf("separation %g horizontal %v: got %.9f: %v", separation, horizontal, scene.Light, err)
			}
		}
	}
}

// Covers REQ-009, AC-013.
func TestDecodeRequestRefusesMissingAndInvalidThenAcceptsValid(t *testing.T) {
	for _, input := range []string{`{`, `{}`, `{"time":0,"orbits":[]}`, `{"time":0,"orbits":[{},{}]}`, `{"time":0,"orbits":[{"axis":0,"period":1,"epoch":0,"impact":0,"radius":1},{}]}`} {
		if _, err := DecodeRequest([]byte(input)); err == nil {
			t.Fatalf("accepted %s", input)
		}
	}
	valid := `{"time":0,"orbits":[{"axis":3,"period":12,"epoch":0,"impact":0,"radius":0.2},{"axis":3,"period":12,"epoch":0,"impact":0,"radius":0.2}]}`
	if _, err := DecodeRequest([]byte(valid)); err != nil {
		t.Fatal(err)
	}
}

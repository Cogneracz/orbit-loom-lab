package wasm

import (
	"encoding/json"
	"errors"
	"math"
)

type Orbit struct {
	Axis   float64 `json:"axis"`
	Period float64 `json:"period"`
	Epoch  float64 `json:"epoch"`
	Impact float64 `json:"impact"`
	Radius float64 `json:"radius"`
}

type Request struct {
	Time   float64 `json:"time"`
	Orbits []Orbit `json:"orbits"`
}

type Planet struct {
	X      float64 `json:"x"`
	Y      float64 `json:"y"`
	Z      float64 `json:"z"`
	Radius float64 `json:"radius"`
	State  string  `json:"state"`
}

type Scene struct {
	Planets []Planet `json:"planets"`
	Light   float64  `json:"light"`
}

func finiteBounded(value float64) bool {
	return !math.IsNaN(value) && !math.IsInf(value, 0) && math.Abs(value) <= 1_000_000
}

func validate(request Request) error {
	if !finiteBounded(request.Time) || len(request.Orbits) != 2 {
		return errors.New("invalid time or orbit count")
	}
	for _, orbit := range request.Orbits {
		if !finiteBounded(orbit.Axis) || !finiteBounded(orbit.Period) || !finiteBounded(orbit.Epoch) || !finiteBounded(orbit.Impact) || !finiteBounded(orbit.Radius) || orbit.Axis <= 0 || orbit.Period < 0.000001 || orbit.Radius <= 0 {
			return errors.New("invalid orbit")
		}
	}
	return nil
}

func DecodeRequest(data []byte) (Request, error) {
	var raw struct {
		Time   *float64 `json:"time"`
		Orbits []struct {
			Axis   *float64 `json:"axis"`
			Period *float64 `json:"period"`
			Epoch  *float64 `json:"epoch"`
			Impact *float64 `json:"impact"`
			Radius *float64 `json:"radius"`
		} `json:"orbits"`
	}
	if err := json.Unmarshal(data, &raw); err != nil {
		return Request{}, err
	}
	if raw.Time == nil || len(raw.Orbits) != 2 {
		return Request{}, errors.New("missing time or orbit")
	}
	request := Request{Time: *raw.Time, Orbits: make([]Orbit, 2)}
	for i, orbit := range raw.Orbits {
		if orbit.Axis == nil || orbit.Period == nil || orbit.Epoch == nil || orbit.Impact == nil || orbit.Radius == nil {
			return Request{}, errors.New("missing orbit field")
		}
		request.Orbits[i] = Orbit{*orbit.Axis, *orbit.Period, *orbit.Epoch, *orbit.Impact, *orbit.Radius}
	}
	return request, validate(request)
}

func Compute(request Request) (Scene, error) {
	if err := validate(request); err != nil {
		return Scene{}, err
	}
	scene := Scene{Planets: make([]Planet, 2), Light: 100}
	anyCrossing := false
	for i, orbit := range request.Orbits {
		angle := 2 * math.Pi * (request.Time - orbit.Epoch) / orbit.Period
		planet := Planet{X: orbit.Axis * math.Sin(angle), Y: orbit.Impact * math.Cos(angle), Z: orbit.Axis * math.Cos(angle), Radius: orbit.Radius, State: "clear"}
		if planet.Z > 0 && positiveOverlap(disk{radius: 1}, disk{x: planet.X, y: planet.Y, radius: planet.Radius}) {
			planet.State = "crossing"
			anyCrossing = true
		}
		scene.Planets[i] = planet
	}
	if !anyCrossing {
		return scene, nil
	}
	star := disk{radius: 1}
	covered := 0.0
	var foreground []disk
	for _, planet := range scene.Planets {
		if planet.State == "crossing" && planet.Radius >= 0.0001 {
			foreground = append(foreground, disk{x: planet.X, y: planet.Y, radius: planet.Radius})
		}
	}
	for _, planet := range foreground {
		covered += intersectionArea([]disk{star, planet})
	}
	if len(foreground) == 2 {
		covered -= intersectionArea([]disk{star, foreground[0], foreground[1]})
	}
	scene.Light = math.Round(math.Max(0, math.Min(100, 100*(1-covered/math.Pi)))*1_000_000) / 1_000_000
	return scene, nil
}

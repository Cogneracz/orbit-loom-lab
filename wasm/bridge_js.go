//go:build js && wasm

package main

import (
	"encoding/json"
	"syscall/js"
)

func main() {
	callback := js.FuncOf(func(_ js.Value, args []js.Value) any {
		var result any
		if len(args) != 1 || args[0].Type() != js.TypeString {
			result = map[string]string{"error": "expected JSON request"}
		} else if request, err := DecodeRequest([]byte(args[0].String())); err != nil {
			result = map[string]string{"error": err.Error()}
		} else if scene, err := Compute(request); err != nil {
			result = map[string]string{"error": err.Error()}
		} else {
			result = map[string]any{"scene": scene}
		}
		encoded, _ := json.Marshal(result)
		return string(encoded)
	})
	js.Global().Set("orbitTransit", callback)
	js.Global().Call("orbitTransitReady")
	select {}
}

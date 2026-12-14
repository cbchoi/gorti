package parser

import "testing"

func TestDimensionDataTypeAcrossModules(t *testing.T) {
	dim := Module{Path: "dimensions.xml", XML: []byte(`<objectModel><dimensions><dimension><name>Color</name><dataType>ColorType</dataType><upperBound>8</upperBound></dimension></dimensions></objectModel>`)}
	types := Module{Path: "types.xml", XML: []byte(`<objectModel><dataTypes><simpleDataTypes><simpleData><name>ColorType</name><representation>HLAinteger32BE</representation></simpleData></simpleDataTypes></dataTypes></objectModel>`)}
	for _, modules := range [][]Module{{dim, types}, {types, dim}} {
		result, err := Parse(modules)
		if err != nil || result.FOM == nil || len(result.Diagnostics) > 0 {
			t.Fatalf("cross-module reference: %v %v", err, result.Diagnostics)
		}
	}
	result, err := Parse([]Module{dim})
	if err != nil || result.FOM != nil || !result.HasCode("FOM-001") || result.Diagnostics[0].ModulePath != dim.Path {
		t.Fatalf("missing type: %v %v", err, result.Diagnostics)
	}
}

func TestSynchronizationPointIsScoped(t *testing.T) {
	const prefix = `<objectModel xmlns="http://standards.ieee.org/IEEE1516-2010">`
	const point = `<synchronizationPoint><label>Ready</label><dataType>NA</dataType><capability>NA</capability><semantics>Ready</semantics></synchronizationPoint>`
	for _, tc := range []struct {
		body  string
		valid bool
	}{{"<synchronizations>" + point + "</synchronizations>", true}, {point, false}, {"<objects>" + point + "</objects>", false}} {
		res, err := Parse([]Module{{Path: "test.xml", XML: []byte(prefix + tc.body + "</objectModel>")}})
		if err != nil || (res.FOM != nil) != tc.valid || (!tc.valid && !res.HasCode("FOM-009")) {
			t.Fatalf("%s: %v %v", tc.body, err, res.Diagnostics)
		}
	}
}

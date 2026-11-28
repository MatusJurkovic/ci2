#version 3.7;
global_settings { assumed_gamma 1.0 }
background { color rgb <1, 1, 1> }

camera {
  location <0, 0, -22>
  look_at <0, 0, 0>
}

light_source { <10, 15, -30> color rgb <1, 1, 1> }

#declare Ethanol = union {
  sphere { <0.9448, 0.0310, 0.0751>, 0.45 pigment { rgb <0.25, 0.25, 0.25> } finish { phong 0.6 } }
  sphere { <2.4593, 0.0264, 0.0722>, 0.45 pigment { rgb <0.25, 0.25, 0.25> } finish { phong 0.6 } }
  sphere { <2.9406, -0.5091, -1.1519>, 0.42 pigment { rgb <0.85, 0.10, 0.10> } finish { phong 0.6 } }
  sphere { <0.5579, 0.4563, 1.0054>, 0.28 pigment { rgb <0.90, 0.90, 0.90> } finish { phong 0.6 } }
  sphere { <0.5544, -0.9859, -0.0364>, 0.28 pigment { rgb <0.90, 0.90, 0.90> } finish { phong 0.6 } }
  sphere { <0.5596, 0.6141, -0.7679>, 0.28 pigment { rgb <0.90, 0.90, 0.90> } finish { phong 0.6 } }
  sphere { <2.8516, -0.5758, 0.8974>, 0.28 pigment { rgb <0.90, 0.90, 0.90> } finish { phong 0.6 } }
  sphere { <2.8455, 1.0448, 0.1743>, 0.28 pigment { rgb <0.90, 0.90, 0.90> } finish { phong 0.6 } }
  sphere { <2.6015, -1.4173, -1.2280>, 0.28 pigment { rgb <0.90, 0.90, 0.90> } finish { phong 0.6 } }
  cylinder { <0.9448, 0.0310, 0.0751>, <2.4593, 0.0264, 0.0722>, 0.14 pigment { rgb <0.6, 0.6, 0.6> } finish { phong 0.4 } }
  cylinder { <0.9448, 0.0310, 0.0751>, <0.5579, 0.4563, 1.0054>, 0.14 pigment { rgb <0.6, 0.6, 0.6> } finish { phong 0.4 } }
  cylinder { <0.9448, 0.0310, 0.0751>, <0.5544, -0.9859, -0.0364>, 0.14 pigment { rgb <0.6, 0.6, 0.6> } finish { phong 0.4 } }
  cylinder { <0.9448, 0.0310, 0.0751>, <0.5596, 0.6141, -0.7679>, 0.14 pigment { rgb <0.6, 0.6, 0.6> } finish { phong 0.4 } }
  cylinder { <2.4593, 0.0264, 0.0722>, <2.9406, -0.5091, -1.1519>, 0.14 pigment { rgb <0.6, 0.6, 0.6> } finish { phong 0.4 } }
  cylinder { <2.4593, 0.0264, 0.0722>, <2.8516, -0.5758, 0.8974>, 0.14 pigment { rgb <0.6, 0.6, 0.6> } finish { phong 0.4 } }
  cylinder { <2.4593, 0.0264, 0.0722>, <2.8455, 1.0448, 0.1743>, 0.14 pigment { rgb <0.6, 0.6, 0.6> } finish { phong 0.4 } }
  cylinder { <2.9406, -0.5091, -1.1519>, <2.6015, -1.4173, -1.2280>, 0.14 pigment { rgb <0.6, 0.6, 0.6> } finish { phong 0.4 } }
}

#declare HexRadius = 5.5;
#for (I, 0, 5)
  #declare AngleRad = radians(I * 60);
  object {
    Ethanol
    rotate <0, 0, I * 60>
    translate <HexRadius * cos(AngleRad), HexRadius * sin(AngleRad), 0>
  }
#end

[out:json][timeout:45];
(
  // Sede CAMPUS: Campus Universitario Universidad Autónoma Gabriel René Moreno
  node["entrance"](-17.780353,-63.193973,-17.774413,-63.189486);
  node["barrier"="gate"](-17.780353,-63.193973,-17.774413,-63.189486);
  way["highway"~"^(footway|path|pedestrian|steps|service)$"](-17.780353,-63.193973,-17.774413,-63.189486);
  // Sede CU: Ciudadela Universitaria UAGRM
  node["entrance"](-17.779698,-63.199596,-17.772215,-63.191864);
  node["barrier"="gate"](-17.779698,-63.199596,-17.772215,-63.191864);
  way["highway"~"^(footway|path|pedestrian|steps|service)$"](-17.779698,-63.199596,-17.772215,-63.191864);
  // Sede VALLECITO: UAGRM El Vallecito
  node["entrance"](-17.700979,-63.149719,-17.694469,-63.140324);
  node["barrier"="gate"](-17.700979,-63.149719,-17.694469,-63.140324);
  way["highway"~"^(footway|path|pedestrian|steps|service)$"](-17.700979,-63.149719,-17.694469,-63.140324);
);
out body geom;

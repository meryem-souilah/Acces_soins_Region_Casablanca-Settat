// Configuration de la webmap : adresse du service, couleurs par thème (jour / nuit) et symboles.
// La légende de la page est générée depuis ces mêmes valeurs : carte et légende ne peuvent pas diverger.

const CONFIG = {
  api: "http://localhost:9000/collections/diffusion.",
  centre: [-7.7, 33.15],
  zoom: 7.9,
  zoomMobile: 6.4,
  attributionFond: "Fond : Esri, HERE, Garmin, © contributeurs d'OpenStreetMap",

  // Libellés communs aux deux thèmes
  libellesNiveaux: {
    1: "Niveau 1 · centre de santé, dispensaire",
    2: "Niveau 2 · hôpital, clinique",
    3: "Niveau 3 · CHU, hôpital régional",
  },
  libellesGravite: {
    "desservi": "30 min ou moins (desservi)",
    "modérée": "30 à 60 min",
    "sévère": "60 à 120 min",
    "très sévère": "plus de 120 min",
  },

  themes: {
    // ── Jour : fonds clairs, rampe chaude jaune → rouge brique, accent vert-bleu sobre ──
    clair: {
      classesCommune: [
        { max: 10,  couleur: "#fff1c2", libelle: "moins de 10 %" },
        { max: 25,  couleur: "#fdcb6e", libelle: "10 à 25 %" },
        { max: 50,  couleur: "#f39a4b", libelle: "25 à 50 %" },
        { max: 75,  couleur: "#d4592a", libelle: "50 à 75 %" },
        { max: 101, couleur: "#8f2310", libelle: "plus de 75 %" },
      ],
      niveaux: { 1: { couleur: "#15803d", rayon: 3.5 }, 2: { couleur: "#1d4ed8", rayon: 5.5 }, 3: { couleur: "#111827", rayon: 8 } },
      gravites: { "desservi": "#3fb37f", "modérée": "#f2c94c", "sévère": "#f2994a", "très sévère": "#c0392b" },
      foyer: "#7c3aed",
      cible: "#0b57d0",
      contourCommune: "rgba(31,36,48,0.30)",
      contourProvince: "#1f2430",
      traitEtab: "#ffffff",
      opaciteCommunes: 0.80,
      opaciteLieux: 0.55,
      fond: "https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
      fondLieux: "https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
    },
    // ── Nuit : fonds sombres, rampe gris-bleu → rose vif, accent vert acide ──
    sombre: {
      classesCommune: [
        { max: 10,  couleur: "#3a4150", libelle: "moins de 10 %" },
        { max: 25,  couleur: "#5b3f66", libelle: "10 à 25 %" },
        { max: 50,  couleur: "#8f3a78", libelle: "25 à 50 %" },
        { max: 75,  couleur: "#c8206b", libelle: "50 à 75 %" },
        { max: 101, couleur: "#ff005b", libelle: "plus de 75 %" },
      ],
      niveaux: { 1: { couleur: "#4ade80", rayon: 3.5 }, 2: { couleur: "#38bdf8", rayon: 5.5 }, 3: { couleur: "#ffffff", rayon: 8 } },
      gravites: { "desservi": "#4ade80", "modérée": "#facc15", "sévère": "#fb923c", "très sévère": "#ff005b" },
      foyer: "#a78bfa",
      cible: "#d1fe17",
      contourCommune: "rgba(255,255,255,0.22)",
      contourProvince: "#ffffff",
      traitEtab: "#0f1113",
      opaciteCommunes: 0.80,
      opaciteLieux: 0.60,
      fond: "https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}",
      fondLieux: "https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
    },
  },
};

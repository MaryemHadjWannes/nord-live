const fs = require('fs');
const path = require('path');
const L = require('./lib');
const { group, node, cylinder, arrow, badge, label, note, legendItem, svg, text, toSvg, gen, C, nextSeed } = L;

const OUT = process.argv[2] || '.';
fs.mkdirSync(OUT, { recursive: true });
const write = (name, s) => fs.writeFileSync(path.join(OUT, name), s);

// ---------------------------------------------------------------- 1. Architecture
{
  let b = '';
  b += group(40, 150, 270, 320, 'orange', 'Sources publiques, gratuites');
  b += node(60, 195, 230, 80, 'yellow', "V'Lille", ['open data MEL, toutes les 60 s']);
  b += node(60, 290, 230, 80, 'yellow', 'Open-Meteo', ['météo 10 min, air 30 min']);
  b += node(60, 385, 230, 70, 'grey', "Hub'Eau", ['cours d\'eau, en option'], { dashed: true });

  b += node(380, 250, 190, 120, 'blue', 'Producteur', ['Python', 'une tâche par source']);
  b += cylinder(650, 225, 240, 190, 'yellow', 'Kafka', ['4 topics', 'vlille.stations', 'weather.current', 'air.current', 'hubeau.levels'], { size: 14 });
  b += node(1000, 250, 200, 120, 'purple', 'Consommateur', ['valide les messages', 'écrit par lots']);
  b += cylinder(1000, 520, 200, 190, 'cyan', 'PostGIS', ['dernier état', 'historique', 'index spatial']);

  b += group(40, 490, 545, 250, 'lgreen', 'Navigateur');
  b += node(350, 555, 220, 120, 'green', 'Carte MapLibre', ['vélos, météo, air', "recherche d'adresse"]);
  b += node(60, 535, 230, 70, 'yellow', 'IGN Géoplateforme', ['fond de carte']);
  b += node(60, 630, 230, 70, 'yellow', 'Base Adresse Nationale', ["recherche d'adresse"], { titleSize: 17 });
  b += node(680, 555, 210, 120, 'blue', 'API FastAPI', ['/api/bikes, /api/nearby', 'weather, air, rivers'], { size: 14 });

  b += arrow([[310, 310], [380, 310]], 'blue');
  b += arrow([[570, 310], [650, 310]], 'blue');
  b += arrow([[890, 310], [1000, 310]], 'purple');
  b += arrow([[1100, 370], [1100, 520]], 'purple');
  b += arrow([[1000, 615], [890, 615]], 'cyan');
  b += arrow([[680, 615], [570, 615]], 'green');
  b += arrow([[290, 570], [350, 575]], 'orange', { dashed: true });
  b += arrow([[290, 665], [350, 655]], 'orange', { dashed: true });

  b += badge(345, 310, 1, 'blue') + label(345, 285, 'lit', 'blue');
  b += badge(610, 310, 2, 'blue') + label(610, 285, 'publie', 'blue');
  b += badge(945, 310, 3, 'purple') + label(945, 285, 'lit', 'purple');
  b += badge(1100, 445, 4, 'purple') + label(1122, 450, 'écrit (SQL)', 'purple', { anchor: 'start' });
  b += badge(945, 615, 5, 'cyan') + label(945, 590, 'SQL', 'cyan');
  b += badge(625, 615, 6, 'green') + label(630, 590, 'GeoJSON', 'green', { size: 14 });
  b += label(320, 760, 'pointillés : appels directs du navigateur', 'orange', { size: 14 });

  b += legendItem(50, 800, 1, 'blue', 'Lire', 'le producteur interroge chaque API à son rythme');
  b += legendItem(50, 840, 2, 'blue', 'Publier', 'un message JSON par station ou par ville');
  b += legendItem(50, 880, 3, 'purple', 'Consommer', 'lecture par lots, messages invalides ignorés');
  b += legendItem(680, 800, 4, 'purple', 'Écrire', 'dernier état en base, historique conservé');
  b += legendItem(680, 840, 5, 'cyan', 'Interroger', "l'API lit PostGIS (requêtes spatiales)");
  b += legendItem(680, 880, 6, 'green', 'Afficher', 'la carte relit le GeoJSON toutes les 30 s');
  b += note(40, 915, 1200, 44, 'red', "Si un composant tombe, Kafka garde les messages : le consommateur reprend au dernier offset validé.");
  write('architecture.svg', svg(1280, 985, 'Nord Live · le chemin d\'une donnée', 'Des API publiques à la carte, en six étapes. Kafka sépare la collecte de l\'affichage.', b));
}

// ---------------------------------------------------------------- 2. Séquence : recherche d'adresse
{
  let b = '';
  const actors = [
    [140, 'purple', 'Utilisateur', ''],
    [400, 'green', 'Navigateur', 'carte MapLibre'],
    [660, 'yellow', 'BAN', 'Base Adresse Nationale'],
    [920, 'blue', 'API', 'FastAPI'],
    [1160, 'cyan', 'PostGIS', 'base de données'],
  ];
  for (const [cx, col, t, s] of actors) {
    b += node(cx - 100, 130, 200, 76, col, t, s ? [s] : [], { size: 14 });
    b += toSvg(gen.line(cx, 206, cx, 770, { stroke: '#adb5bd', strokeWidth: 1.5, roughness: 0.8, seed: nextSeed() }), '7 8');
  }
  const X = Object.fromEntries(actors.map(([cx, , t]) => [t, cx]));
  const msgs = [
    ['Utilisateur', 'Navigateur', 'tape une adresse', 'purple', false],
    ['Navigateur', 'BAN', 'recherche (q)', 'green', false],
    ['BAN', 'Navigateur', 'adresses (lon, lat)', 'yellow', true],
    ['Navigateur', 'API', 'GET /api/nearby?lat&lon&radius=500', 'green', false],
    ['API', 'PostGIS', 'ST_DWithin, 500 m', 'blue', false],
    ['PostGIS', 'API', 'stations proches', 'cyan', true],
    ['API', 'Navigateur', 'stations, météo, air', 'blue', true],
    ['Navigateur', 'Utilisateur', 'marqueur et panneau', 'green', true],
  ];
  msgs.forEach(([from, to, t, col, dashed], i) => {
    const y = 268 + i * 62;
    const dir = X[to] > X[from] ? 1 : -1;
    b += arrow([[X[from] + 6 * dir, y], [X[to] - 6 * dir, y]], col, { dashed });
    b += badge(X[from] + 24 * dir, y, i + 1, col);
    b += label((X[from] + X[to]) / 2 + 14 * dir, y - 12, t, col, { size: 15 });
  });
  b += note(40, 790, 1200, 44, 'red', "L'adresse est résolue par la BAN depuis le navigateur : l'API ne reçoit que des coordonnées.");
  write('recherche-adresse.svg', svg(1280, 860, "Recherche d'une adresse", 'Qui parle à qui quand on tape une adresse. Les flèches en pointillé sont des réponses.', b));
}

// ---------------------------------------------------------------- 3. Modèle de données
{
  let b = '';
  function table(x, y, w, color, name, rows, o = {}) {
    const rh = 27, hh = 44;
    const h = hh + rows.length * rh + 12;
    const [stroke, fill] = C[color];
    b += toSvg(gen.path(L.rrectPath(x, y, w, h, 10), { stroke, fill: '#ffffff', fillStyle: 'solid', strokeWidth: 2.2, roughness: 1.1, seed: nextSeed() }));
    b += toSvg(gen.path(L.rrectPath(x, y, w, hh, 10), { stroke, fill, fillStyle: 'solid', strokeWidth: 2.2, roughness: 1.1, seed: nextSeed() }));
    b += text(x + 16, y + 29, name, { size: 20, weight: 'bold', anchor: 'start' });
    rows.forEach(([col, type, pk], i) => {
      const ry = y + hh + 22 + i * rh;
      b += text(x + 16, ry, col, { size: 15, anchor: 'start' });
      b += text(x + w - 16, ry, type, { size: 14, anchor: 'end', italic: true, fill: '#5b6670' });
      if (pk) b += text(x + w * 0.52, ry, 'PK', { size: 13, weight: 'bold', anchor: 'start', fill: stroke });
    });
    return h;
  }
  const h1 = table(40, 150, 330, 'cyan', 'bike_stations', [
    ['station_id', 'text', 1], ['name', 'text'], ['status', 'text'], ['bikes', 'integer'], ['docks', 'integer'],
    ['geom', 'Point 4326, index GiST'], ['observed_at', 'timestamptz'],
  ]);
  table(40, 470, 330, 'cyan', 'bike_history', [
    ['station_id', 'text', 1], ['observed_at', 'timestamptz', 1], ['bikes', 'integer'], ['docks', 'integer'],
  ]);
  b += arrow([[205, 470], [205, 150 + h1 + 4]], 'cyan');
  b += label(215, 150 + h1 + 52, '1 station, N mesures', 'cyan', { anchor: 'start', size: 14 });

  table(470, 150, 330, 'yellow', 'weather_obs', [
    ['city', 'text', 1], ['observed_at', 'timestamptz', 1], ['lat', 'double'], ['lon', 'double'],
    ['temperature_c', 'real'], ['precipitation_mm', 'real'], ['wind_kmh', 'real'], ['weather_code', 'integer'],
  ]);
  table(470, 470, 330, 'green', 'air_obs', [
    ['city', 'text', 1], ['observed_at', 'timestamptz', 1], ['lat', 'double'], ['lon', 'double'],
    ['european_aqi', 'real'], ['pm10', 'real'], ['pm2_5', 'real'], ['no2', 'real'], ['o3', 'real'],
  ]);
  table(900, 150, 340, 'purple', 'river_obs', [
    ['station_code', 'text', 1], ['observed_at', 'timestamptz', 1], ['name', 'text'], ['geom', 'Point 4326'], ['level_mm', 'real'],
  ]);

  b += node(900, 400, 340, 120, 'orange', 'Vues *_latest', ['weather_latest, air_latest, river_latest', 'dernière mesure par ville ou station'], { size: 14 });
  b += arrow([[800, 300], [850, 300], [850, 450], [900, 450]], 'yellow');
  b += arrow([[800, 640], [850, 640], [850, 490], [900, 490]], 'green');
  b += arrow([[1070, 340], [1070, 400]], 'purple');
  b += node(900, 600, 340, 90, 'blue', 'API FastAPI', ['/api/weather, /api/air, /api/rivers'], { size: 14 });
  b += arrow([[1070, 520], [1070, 600]], 'orange');
  b += label(1082, 566, 'SELECT', 'orange', { anchor: 'start', size: 14 });
  b += label(1070, 718, 'bike_stations est lue directement par\n/api/bikes et /api/nearby', 'blue', { size: 13 });

  b += note(40, 775, 1200, 44, 'red', 'Clés composées (ville + date) : un message rejoué par Kafka ne crée pas de doublon (ON CONFLICT DO NOTHING).');
  write('modele-donnees.svg', svg(1280, 845, 'Modèle de données', 'Cinq tables, trois vues. PostGIS stocke les points géographiques (SRID 4326).', b));
}

// ---------------------------------------------------------------- 4. Du code au déploiement
{
  let b = '';
  b += node(40, 300, 160, 100, 'blue', 'Toi', ['git push', 'sur main']);
  b += group(260, 160, 330, 480, 'lgreen', 'GitHub Actions · en place');
  b += node(290, 215, 270, 90, 'green', 'lint', ['ruff check']);
  b += node(290, 345, 270, 90, 'green', 'tests', ['pytest, 3 services']);
  b += node(290, 475, 270, 90, 'green', 'build', ['docker compose build']);
  b += arrow([[425, 305], [425, 345]], 'green');
  b += arrow([[425, 435], [425, 475]], 'green');

  b += group(660, 160, 290, 480, 'grey', 'Étape 4 · à venir', { dashed: true });
  b += node(685, 215, 240, 90, 'grey', 'Scan Trivy', ['images et dépendances'], { dashed: true });
  b += node(685, 345, 240, 90, 'grey', 'Terraform', ['fmt, validate, plan'], { dashed: true });
  b += node(685, 475, 240, 90, 'grey', 'Push GHCR', ['images versionnées'], { dashed: true });

  b += group(1010, 160, 240, 480, 'grey', 'Étape 5 · à venir', { dashed: true });
  b += node(1030, 215, 200, 90, 'grey', 'Argo CD', ['synchronise depuis Git'], { dashed: true, size: 14 });
  b += node(1030, 345, 200, 110, 'grey', 'Cluster kind', ['Kafka, PostGIS,', 'services (Terraform)'], { dashed: true, size: 14 });
  b += node(1030, 495, 200, 90, 'grey', 'Grafana', ['métriques, alertes'], { dashed: true, size: 14 });

  b += arrow([[200, 350], [260, 350]], 'blue');
  b += arrow([[590, 350], [660, 350]], 'grey', { dashed: true });
  b += arrow([[950, 350], [1010, 350]], 'grey', { dashed: true });
  b += badge(230, 350, 1, 'blue') + label(230, 322, 'push', 'blue');
  b += badge(625, 350, 2, 'grey') + label(625, 322, 'si vert', 'grey');
  b += badge(980, 350, 3, 'grey') + label(980, 322, 'image', 'grey');

  b += toSvg(gen.path(L.rrectPath(50, 690, 30, 20, 4), { stroke: C.green[0], fill: C.green[1], fillStyle: 'solid', strokeWidth: 2, roughness: 1, seed: nextSeed() }));
  b += text(95, 706, 'en place', { size: 15, anchor: 'start', italic: true });
  b += toSvg(gen.path(L.rrectPath(220, 690, 30, 20, 4), { stroke: C.grey[0], fill: C.grey[1], fillStyle: 'solid', strokeWidth: 2, roughness: 1, seed: nextSeed() }), '5 4');
  b += text(265, 706, 'à venir', { size: 15, anchor: 'start', italic: true });
  b += note(40, 735, 1210, 44, 'orange', 'Chaque étape se termine par un résultat visible : badge vert, terraform apply en local, tableau Grafana.');
  write('ci-cd.svg', svg(1290, 805, 'Du code au déploiement', 'Le pipeline actuel et la suite prévue, étape par étape.', b));
}
console.log('ok');

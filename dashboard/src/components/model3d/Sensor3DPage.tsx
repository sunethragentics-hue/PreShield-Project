import React, { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';

export type Hazard3D = 'FLOOD' | 'LANDSLIDE' | 'QUAKE';

export interface SensorSpec {
  id: string;
  name: string;
  shortLabel: string;
  icon: string;
  color: string;
  placement: string;
  checks: string;
  howItWorks: string;
  whenIssue: string;
  hazards: Hazard3D[];
}

const SENSORS: SensorSpec[] = [
  {
    id: 'rain',
    name: 'Tipping-Bucket Rain Gauge',
    shortLabel: 'Rain',
    icon: '🌧️',
    color: '#0ea5e9',
    placement: 'Open hilltop tripod',
    checks: 'Rainfall speed',
    howItWorks: 'Funnel catches rain; a tiny bucket tips each time it fills and counts every millimeter.',
    whenIssue: 'Flashes alert when rain pours faster than ground can absorb.',
    hazards: ['FLOOD', 'LANDSLIDE'],
  },
  {
    id: 'water',
    name: 'Radar Water Level Sensor',
    shortLabel: 'Water',
    icon: '💧',
    color: '#2563eb',
    placement: 'Gantry arm above river',
    checks: 'River height',
    howItWorks: 'Fires gentle radar pulses down at the water and times how fast they bounce back.',
    whenIssue: 'Sends warning as water climbs—before reaching any house.',
    hazards: ['FLOOD'],
  },
  {
    id: 'soil',
    name: 'Soil Moisture Probe',
    shortLabel: 'Soil',
    icon: '🌱',
    color: '#16a34a',
    placement: 'Buried in the soil layer',
    checks: 'Ground wetness',
    howItWorks: 'Steel prongs sense electrical changes as water fills spaces between soil grains.',
    whenIssue: 'Flags when soil is 100% full and runoff or slides can begin.',
    hazards: ['FLOOD', 'LANDSLIDE'],
  },
  {
    id: 'tilt',
    name: 'Slope Tilt Sensor (Inclinometer)',
    shortLabel: 'Tilt',
    icon: '📐',
    color: '#d97706',
    placement: 'Steep hillside concrete pad',
    checks: 'Hill angle',
    howItWorks: 'Gravity sensor measures leaning down to 0.01° as the slope creeps.',
    whenIssue: 'Catches tiny leaning hours before a landslide lets go.',
    hazards: ['LANDSLIDE'],
  },
  {
    id: 'disp',
    name: 'Ground Shift Sensor (Extensometer)',
    shortLabel: 'Shift',
    icon: '↔️',
    color: '#ea580c',
    placement: 'Across slope crack zone',
    checks: 'Crack widening',
    howItWorks: 'Sliding steel rod spans two piers and measures millimeter stretching.',
    whenIssue: 'Alerts instantly when a slope crack starts pulling apart.',
    hazards: ['LANDSLIDE', 'QUAKE'],
  },
  {
    id: 'quake',
    name: 'Quake & Vibration Seismometer',
    shortLabel: 'Quake',
    icon: '⚡',
    color: '#9333ea',
    placement: 'Bolted to solid bedrock',
    checks: 'Ground shaking',
    howItWorks: '3-axis sensor listens inside solid rock for fast tremor waves.',
    whenIssue: 'Detects shaking in milliseconds and triggers instant alerts.',
    hazards: ['QUAKE'],
  },
  {
    id: 'hub',
    name: 'Solar Signal Relay Tower',
    shortLabel: 'Tower',
    icon: '📡',
    color: '#0f766e',
    placement: 'High ground crest',
    checks: 'Receives & broadcasts',
    howItWorks: 'Solar hub gathers wireless sensor signals, cross-checks them, and sends alerts.',
    whenIssue: 'Confirms multiple sensors agree, then broadcasts phone warnings.',
    hazards: ['FLOOD', 'LANDSLIDE', 'QUAKE'],
  },
];

// Deterministic pseudo-random helper (keeps lint 100% pure)
function seededRand(seed: number): number {
  const x = Math.sin(seed * 127.1 + 311.7) * 43758.5453123;
  return x - Math.floor(x);
}

// Compute live simulated reading for each sensor from (hazard, intensity 0..1)
function getLiveReading(sensorId: string, hazard: Hazard3D, intensity: number): { value: string; alert: boolean; watch: boolean } {
  const p = Math.max(0, Math.min(1, intensity));
  if (sensorId === 'rain') {
    const val = hazard === 'QUAKE' ? 4 : Math.round(6 + p * (hazard === 'FLOOD' ? 62 : 48));
    return { value: `${val} mm`, alert: hazard !== 'QUAKE' && p >= 0.62, watch: hazard !== 'QUAKE' && p >= 0.3 };
  }
  if (sensorId === 'water') {
    const val = hazard === 'FLOOD' ? 1.2 + p * 3.3 : 1.2;
    return { value: `${val.toFixed(1)} m`, alert: hazard === 'FLOOD' && p >= 0.62, watch: hazard === 'FLOOD' && p >= 0.3 };
  }
  if (sensorId === 'soil') {
    const val = hazard === 'QUAKE' ? 36 : Math.round(38 + p * 54);
    return { value: `${val}%`, alert: hazard !== 'QUAKE' && p >= 0.65, watch: hazard !== 'QUAKE' && p >= 0.32 };
  }
  if (sensorId === 'tilt') {
    const val = hazard === 'LANDSLIDE' ? 0.5 + p * 4.5 : 0.5;
    return { value: `${val.toFixed(1)}°`, alert: hazard === 'LANDSLIDE' && p >= 0.6, watch: hazard === 'LANDSLIDE' && p >= 0.28 };
  }
  if (sensorId === 'disp') {
    const val = hazard === 'LANDSLIDE' ? p * 22 : hazard === 'QUAKE' ? p * 14 : 0.2;
    return { value: `${val.toFixed(1)} mm`, alert: hazard !== 'FLOOD' && p >= 0.62, watch: hazard !== 'FLOOD' && p >= 0.3 };
  }
  if (sensorId === 'quake') {
    const val = hazard === 'QUAKE' ? 0.02 + p * 0.34 : 0.02;
    return { value: `${val.toFixed(2)} g`, alert: hazard === 'QUAKE' && p >= 0.55, watch: hazard === 'QUAKE' && p >= 0.25 };
  }
  // hub
  return {
    value: p >= 0.62 ? 'Sending!' : p >= 0.3 ? 'Checking' : 'Online',
    alert: p >= 0.62,
    watch: p >= 0.3 && p < 0.62,
  };
}

function terrainHeight(x: number, z: number): number {
  const hillBase = 1.65 / (1 + Math.exp((x + 1.05) * 1.45));
  const ridgeWave = Math.sin(z * 0.55) * 0.14 * Math.max(0, 1 - Math.abs(x + 2.8) / 3.0);
  const riverDist = Math.abs(x - 0.55 - Math.sin(z * 0.42) * 0.28);
  const valleyCarve = Math.exp(-(riverDist * riverDist) / 0.72) * 0.68;
  const micro = Math.sin(x * 1.7 + z * 1.1) * 0.035;
  return 1.38 + hillBase + ridgeWave - valleyCarve + micro;
}

function makeSolarTexture(): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = 256; c.height = 160;
  const ctx = c.getContext('2d')!;
  ctx.fillStyle = '#0f2557'; ctx.fillRect(0, 0, 256, 160);
  ctx.strokeStyle = '#60a5fa'; ctx.lineWidth = 2;
  for (let x = 0; x <= 256; x += 32) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, 160); ctx.stroke(); }
  for (let y = 0; y <= 160; y += 32) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(256, y); ctx.stroke(); }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function makeStrataTexture(): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = 512; c.height = 256;
  const ctx = c.getContext('2d')!;
  const g = ctx.createLinearGradient(0, 0, 0, 256);
  g.addColorStop(0, '#5a3d28');
  g.addColorStop(0.24, '#7c5333');
  g.addColorStop(0.52, '#6b4f3a');
  g.addColorStop(0.7, '#555e69');
  g.addColorStop(1, '#3f4752');
  ctx.fillStyle = g; ctx.fillRect(0, 0, 512, 256);
  for (let i = 0; i < 1400; i++) {
    const x = seededRand(i * 2 + 1) * 512;
    const y = seededRand(i * 2 + 2) * 256;
    const r = seededRand(i * 3 + 5) * 2.2;
    ctx.fillStyle = y > 165 ? 'rgba(203,213,225,0.18)' : 'rgba(28,18,10,0.22)';
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function makeGrassTexture(): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = 256; c.height = 256;
  const ctx = c.getContext('2d')!;
  ctx.fillStyle = '#4e8a4a'; ctx.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 2000; i++) {
    const x = seededRand(i * 5 + 3) * 256;
    const y = seededRand(i * 5 + 7) * 256;
    ctx.fillStyle = i % 2 === 0 ? 'rgba(134,239,172,0.14)' : 'rgba(21,94,37,0.18)';
    ctx.fillRect(x, y, 2, 2);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping; tex.wrapT = THREE.RepeatWrapping; tex.repeat.set(3, 2);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function makeWaterTexture(): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = 256; c.height = 256;
  const ctx = c.getContext('2d')!;
  ctx.fillStyle = '#0ea5e9'; ctx.fillRect(0, 0, 256, 256);
  ctx.strokeStyle = 'rgba(255,255,255,0.32)'; ctx.lineWidth = 3;
  for (let i = 0; i < 18; i++) {
    const y = (i / 18) * 256;
    ctx.beginPath();
    for (let x = 0; x <= 256; x += 16) {
      const yy = y + Math.sin((x / 256) * Math.PI * 2 + i) * 5;
      if (x === 0) ctx.moveTo(x, yy); else ctx.lineTo(x, yy);
    }
    ctx.stroke();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping; tex.wrapT = THREE.RepeatWrapping; tex.repeat.set(1, 2.5);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

interface LabelPos {
  id: string;
  x: number;
  y: number;
  visible: boolean;
}

export interface Sensor3DPageProps {
  currentTheme?: 'light' | 'dark';
}

export const Sensor3DPage: React.FC<Sensor3DPageProps> = ({ currentTheme = 'light' }) => {
  const mountRef = useRef<HTMLDivElement | null>(null);
  const [hazard, setHazard] = useState<Hazard3D>('FLOOD');
  const [intensity, setIntensity] = useState<number>(0); // 0 = calm, 1 = peak disaster
  const [playing, setPlaying] = useState<boolean>(false);
  const [selectedId, setSelectedId] = useState<string>('water');
  const [hoveredInfo, setHoveredInfo] = useState<{ id: string; x: number; y: number } | null>(null);
  const [showLabels, setShowLabels] = useState<boolean>(true);
  const [labelPositions, setLabelPositions] = useState<LabelPos[]>([]);

  const hazardRef = useRef<Hazard3D>(hazard);
  const intensityRef = useRef<number>(intensity);
  const selectedIdRef = useRef<string>(selectedId);
  const hoveredIdRef = useRef<string | null>(null);
  const themeRef = useRef<'light' | 'dark'>(currentTheme);
  const focusTargetRef = useRef<{ pos: THREE.Vector3; target: THREE.Vector3 } | null>(null);
  const sensorAnchorsRef = useRef<Record<string, THREE.Vector3>>({});

  useEffect(() => { hazardRef.current = hazard; }, [hazard]);
  useEffect(() => { intensityRef.current = intensity; }, [intensity]);
  useEffect(() => { selectedIdRef.current = selectedId; }, [selectedId]);
  useEffect(() => { themeRef.current = currentTheme; }, [currentTheme]);

  // Smooth auto-play simulation loop (0% -> 100% over ~7 seconds)
  useEffect(() => {
    if (!playing) return;
    const id = window.setInterval(() => {
      setIntensity((prev) => {
        if (prev >= 1) {
          setPlaying(false);
          return 1;
        }
        return Math.min(1, Number((prev + 0.025).toFixed(3)));
      });
    }, 150);
    return () => window.clearInterval(id);
  }, [playing]);

  const startDemo = (nextHazard?: Hazard3D) => {
    if (nextHazard) setHazard(nextHazard);
    if (intensity >= 0.98 || nextHazard) setIntensity(0);
    setPlaying(true);
  };

  const resetAll = () => {
    setPlaying(false);
    setIntensity(0);
  };

  const focusSensor = (id: string) => {
    setSelectedId(id);
    const anchor = sensorAnchorsRef.current[id];
    if (!anchor) return;
    const offset = id === 'quake' || id === 'soil'
      ? new THREE.Vector3(1.6, 1.3, 3.8)
      : new THREE.Vector3(2.8, 2.0, 3.5);
    focusTargetRef.current = {
      target: anchor.clone().add(new THREE.Vector3(0, -0.25, 0)),
      pos: anchor.clone().add(offset),
    };
  };

  const resetCamera = () => {
    focusTargetRef.current = {
      pos: new THREE.Vector3(8.2, 6.0, 10.2),
      target: new THREE.Vector3(-0.2, 1.5, 0.2),
    };
  };

  useEffect(() => {
    const container = mountRef.current;
    if (!container) return;

    const width = container.clientWidth || 860;
    const height = container.clientHeight || 520;

    const scene = new THREE.Scene();
    const initBg = themeRef.current === 'dark' ? '#101713' : '#dcecf4';
    scene.background = new THREE.Color(initBg);
    scene.fog = new THREE.FogExp2(initBg, 0.02);

    const camera = new THREE.PerspectiveCamera(38, width / height, 0.1, 100);
    camera.position.set(8.2, 6.0, 10.2);

    const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.08;
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    container.innerHTML = '';
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.07;
    controls.target.set(-0.2, 1.5, 0.2);
    controls.minDistance = 3.2;
    controls.maxDistance = 20;
    controls.maxPolarAngle = Math.PI / 2.02;
    controls.addEventListener('start', () => { focusTargetRef.current = null; });

    // Lighting
    scene.add(new THREE.HemisphereLight('#f0f9ff', '#3f3f46', 1.15));
    const sun = new THREE.DirectionalLight('#fff6e5', 1.85);
    sun.position.set(9, 14, 8);
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    sun.shadow.camera.near = 1; sun.shadow.camera.far = 36;
    sun.shadow.camera.left = -7.5; sun.shadow.camera.right = 7.5;
    sun.shadow.camera.top = 7.5; sun.shadow.camera.bottom = -7.5;
    sun.shadow.bias = -0.0005;
    scene.add(sun);
    const rim = new THREE.DirectionalLight('#99f6e4', 0.45);
    rim.position.set(-8, 6, -7);
    scene.add(rim);

    const shadowPlane = new THREE.Mesh(
      new THREE.CircleGeometry(14, 48),
      new THREE.ShadowMaterial({ opacity: 0.16 })
    );
    shadowPlane.rotation.x = -Math.PI / 2;
    shadowPlane.position.y = -0.25;
    shadowPlane.receiveShadow = true;
    scene.add(shadowPlane);

    const grassTex = makeGrassTexture();
    const strataTex = makeStrataTexture();
    const solarTex = makeSolarTexture();
    const waterTex = makeWaterTexture();

    const world = new THREE.Group();
    scene.add(world);

    // Sculpted terrain
    const W = 9.6, D = 5.4, segX = 48, segZ = 28;
    const topGeo = new THREE.PlaneGeometry(W, D, segX, segZ);
    topGeo.rotateX(-Math.PI / 2);
    const topPos = topGeo.attributes.position as THREE.BufferAttribute;
    const colors: number[] = [];
    const cGrass = new THREE.Color('#52944c');
    const cSlopeRock = new THREE.Color('#707568');
    const cBank = new THREE.Color('#9c8668');
    const cWetGrass = new THREE.Color('#3b6e3f');
    for (let i = 0; i < topPos.count; i++) {
      const x = topPos.getX(i), z = topPos.getZ(i);
      const y = terrainHeight(x, z);
      topPos.setY(i, y);
      const riverDist = Math.abs(x - 0.55 - Math.sin(z * 0.42) * 0.28);
      const col = new THREE.Color().copy(cGrass);
      if (riverDist < 1.05) col.lerp(cBank, Math.max(0, 1 - riverDist / 1.05) * 0.85);
      else if (x < -0.5 && x > -2.0) col.lerp(cSlopeRock, 0.25);
      else if (y > 2.5) col.lerp(cWetGrass, 0.3);
      colors.push(col.r, col.g, col.b);
    }
    topGeo.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
    topGeo.computeVertexNormals();
    const terrainMesh = new THREE.Mesh(
      topGeo,
      new THREE.MeshStandardMaterial({ map: grassTex, vertexColors: true, roughness: 0.9, metalness: 0.02 })
    );
    terrainMesh.receiveShadow = true; terrainMesh.castShadow = true;
    world.add(terrainMesh);

    // Cutaway geological strata walls (color darkens smoothly when soil gets soaked!)
    const bottomY = -0.15;
    const strataMat = new THREE.MeshStandardMaterial({ map: strataTex, color: '#ffffff', roughness: 0.94, side: THREE.DoubleSide });
    const buildSkirt = (points: [number, number][]) => {
      const verts: number[] = [], uvs: number[] = [];
      const len = points.length;
      for (let i = 0; i < len - 1; i++) {
        const [x1, z1] = points[i], [x2, z2] = points[i + 1];
        const y1 = terrainHeight(x1, z1), y2 = terrainHeight(x2, z2);
        const u1 = i / (len - 1), u2 = (i + 1) / (len - 1);
        verts.push(x1, bottomY, z1, x2, bottomY, z2, x2, y2, z2, x1, bottomY, z1, x2, y2, z2, x1, y1, z1);
        uvs.push(u1, 0, u2, 0, u2, 1, u1, 0, u2, 1, u1, 1);
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
      g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
      g.computeVertexNormals();
      const m = new THREE.Mesh(g, strataMat);
      m.receiveShadow = true;
      world.add(m);
    };
    const fPts: [number, number][] = [], bPts: [number, number][] = [], lPts: [number, number][] = [], rPts: [number, number][] = [];
    for (let i = 0; i <= segX; i++) { const x = -W / 2 + (i / segX) * W; fPts.push([x, D / 2]); bPts.push([x, -D / 2]); }
    for (let i = 0; i <= segZ; i++) { const z = -D / 2 + (i / segZ) * D; lPts.push([-W / 2, z]); rPts.push([W / 2, z]); }
    buildSkirt(fPts); buildSkirt(bPts); buildSkirt(lPts); buildSkirt(rPts);

    const bottomCap = new THREE.Mesh(
      new THREE.BoxGeometry(W + 0.08, 0.14, D + 0.08),
      new THREE.MeshStandardMaterial({ color: '#27303b', roughness: 0.85, metalness: 0.15 })
    );
    bottomCap.position.y = bottomY - 0.07; bottomCap.receiveShadow = true;
    world.add(bottomCap);

    // Rising River (scales smoothly up to cover banks & threaten town at 100% Flood!)
    const riverMat = new THREE.MeshPhysicalMaterial({
      map: waterTex, color: '#38bdf8', roughness: 0.12, metalness: 0.08, transparent: true, opacity: 0.86, clearcoat: 0.8,
    });
    const riverMesh = new THREE.Mesh(new THREE.BoxGeometry(2.55, 1.0, D - 0.04), riverMat);
    riverMesh.position.set(0.55, 0.45, 0);
    riverMesh.receiveShadow = true;
    world.add(riverMesh);

    // Flood overflow water sheet near town terrace (only rises above 65% Flood!)
    const floodSheetMat = new THREE.MeshBasicMaterial({ color: '#0284c7', transparent: true, opacity: 0 });
    const floodSheet = new THREE.Mesh(new THREE.BoxGeometry(4.2, 0.08, D - 0.08), floodSheetMat);
    floodSheet.position.set(2.5, terrainHeight(2.5, 0) + 0.06, 0);
    world.add(floodSheet);

    // Boulders
    const stoneMat = new THREE.MeshStandardMaterial({ color: '#8a8e94', roughness: 0.92 });
    [[-0.3, 1.8], [-0.25, 0.3], [-0.1, -1.6], [1.45, 2.0], [1.5, -0.8], [1.35, -2.1], [-2.0, -2.1]].forEach(([rx, rz], idx) => {
      const r = 0.12 + (idx % 3) * 0.05;
      const b = new THREE.Mesh(new THREE.DodecahedronGeometry(r, 0), stoneMat);
      b.position.set(rx, terrainHeight(rx, rz) + r * 0.35, rz);
      b.scale.set(1.2, 0.68, 1.0); b.rotation.set(idx, idx * 0.7, 0); b.castShadow = true;
      world.add(b);
    });

    // Road + Houses (gently rattle during Earthquake!)
    const roadMesh = new THREE.Mesh(
      new THREE.BoxGeometry(0.58, 0.04, D - 0.1),
      new THREE.MeshStandardMaterial({ color: '#475569', roughness: 0.92 })
    );
    roadMesh.position.set(2.35, terrainHeight(2.35, 0) + 0.02, 0);
    roadMesh.receiveShadow = true;
    world.add(roadMesh);

    const houses: THREE.Group[] = [];
    const buildHouse = (x: number, z: number, wallColor: string, roofColor: string, rotY: number) => {
      const g = new THREE.Group();
      const baseY = terrainHeight(x, z);
      const wall = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.52, 0.66), new THREE.MeshStandardMaterial({ color: wallColor, roughness: 0.8 }));
      wall.position.y = 0.26; wall.castShadow = true; wall.receiveShadow = true;
      const roof = new THREE.Mesh(new THREE.ConeGeometry(0.64, 0.42, 4), new THREE.MeshStandardMaterial({ color: roofColor, roughness: 0.7 }));
      roof.position.y = 0.71; roof.rotation.y = Math.PI / 4; roof.scale.set(1.02, 1, 0.92); roof.castShadow = true;
      const door = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.26, 0.04), new THREE.MeshStandardMaterial({ color: '#78350f' }));
      door.position.set(0, 0.13, 0.33);
      const winMat = new THREE.MeshStandardMaterial({ color: '#fef08a', emissive: '#facc15', emissiveIntensity: 0.3 });
      const w1 = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.14, 0.04), winMat); w1.position.set(-0.22, 0.3, 0.33);
      const w2 = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.14, 0.04), winMat); w2.position.set(0.22, 0.3, 0.33);
      g.add(wall, roof, door, w1, w2);
      g.position.set(x, baseY - 0.02, z);
      g.rotation.y = rotY;
      world.add(g);
      houses.push(g);
    };
    buildHouse(3.35, -1.55, '#f8fafc', '#b91c1c', -Math.PI / 2);
    buildHouse(3.55, -0.15, '#fef3c7', '#c2410c', -Math.PI / 2 + 0.1);
    buildHouse(3.35, 1.35, '#f1f5f9', '#0f766e', -Math.PI / 2 - 0.08);

    // Trees
    const trunkMat = new THREE.MeshStandardMaterial({ color: '#6b4423', roughness: 0.95 });
    const leafDark = new THREE.MeshStandardMaterial({ color: '#166534', roughness: 0.85 });
    const leafMid = new THREE.MeshStandardMaterial({ color: '#15803d', roughness: 0.82 });
    const buildPine = (x: number, z: number, sc = 1) => {
      const g = new THREE.Group();
      const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.07, 0.38, 8), trunkMat); trunk.position.y = 0.19;
      const l1 = new THREE.Mesh(new THREE.ConeGeometry(0.32, 0.48, 8), leafDark); l1.position.y = 0.5; l1.castShadow = true;
      const l2 = new THREE.Mesh(new THREE.ConeGeometry(0.24, 0.42, 8), leafMid); l2.position.y = 0.78; l2.castShadow = true;
      const l3 = new THREE.Mesh(new THREE.ConeGeometry(0.14, 0.3, 8), leafMid); l3.position.y = 1.02; l3.castShadow = true;
      g.add(trunk, l1, l2, l3); g.scale.setScalar(sc);
      g.position.set(x, terrainHeight(x, z) - 0.03, z);
      world.add(g);
    };
    buildPine(-4.1, -1.9, 1.15); buildPine(-3.8, -0.7, 0.9); buildPine(-4.2, 0.9, 1.05);
    buildPine(-2.4, 2.05, 0.95); buildPine(-1.95, -2.05, 0.88);
    buildPine(4.25, -1.9, 0.95); buildPine(4.35, 0.55, 1.05); buildPine(4.2, 1.9, 0.85);

    // Fault crack glow strip (widens during Landslide!)
    const crackMat = new THREE.MeshBasicMaterial({ color: '#f97316', transparent: true, opacity: 0.0 });
    const crackMesh = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.08, 2.4), crackMat);
    crackMesh.position.set(-1.15, terrainHeight(-1.15, 0.1) + 0.03, 0.1);
    crackMesh.rotation.z = -0.35;
    world.add(crackMesh);

    // Sliding mud/debris boulders (animated during high Landslide!)
    const debris: { mesh: THREE.Mesh; startZ: number; phase: number }[] = [];
    for (let i = 0; i < 10; i++) {
      const m = new THREE.Mesh(
        new THREE.DodecahedronGeometry(0.09 + (i % 3) * 0.03, 0),
        new THREE.MeshStandardMaterial({ color: '#5c3a21', roughness: 0.95 })
      );
      m.visible = false;
      world.add(m);
      debris.push({ mesh: m, startZ: (seededRand(i * 11) - 0.5) * 3.0, phase: i * 0.11 });
    }

    // ── Sensor Hardware ──
    const steelMat = new THREE.MeshStandardMaterial({ color: '#e2e8f0', metalness: 0.75, roughness: 0.25 });
    const darkMetalMat = new THREE.MeshStandardMaterial({ color: '#334155', metalness: 0.65, roughness: 0.38 });
    const concreteMat = new THREE.MeshStandardMaterial({ color: '#9ca3af', roughness: 0.92 });
    const whiteBoxMat = new THREE.MeshStandardMaterial({ color: '#f8fafc', roughness: 0.45, metalness: 0.1 });

    const interactiveMeshes: THREE.Object3D[] = [];
    const beaconMats: Record<string, THREE.MeshStandardMaterial> = {};
    const ringMeshes: Record<string, THREE.Mesh> = {};
    const anchors: Record<string, THREE.Vector3> = {};

    const registerSensor = (id: string, group: THREE.Object3D, beaconLocal: [number, number, number], hex: string, anchorWorld: THREE.Vector3) => {
      const mat = new THREE.MeshStandardMaterial({ color: hex, emissive: hex, emissiveIntensity: 0.7, roughness: 0.2 });
      beaconMats[id] = mat;
      const led = new THREE.Mesh(new THREE.SphereGeometry(0.11, 16, 16), mat);
      led.position.set(...beaconLocal);
      group.add(led);
      const ring = new THREE.Mesh(
        new THREE.RingGeometry(0.18, 0.26, 32),
        new THREE.MeshBasicMaterial({ color: hex, side: THREE.DoubleSide, transparent: true, opacity: 0.75 })
      );
      ring.rotation.x = -Math.PI / 2;
      ring.position.set(beaconLocal[0], beaconLocal[1] - 0.12, beaconLocal[2]);
      group.add(ring);
      ringMeshes[id] = ring;
      const hit = new THREE.Mesh(new THREE.SphereGeometry(0.58, 10, 10), new THREE.MeshBasicMaterial({ visible: false }));
      hit.position.set(beaconLocal[0], beaconLocal[1] - 0.3, beaconLocal[2]);
      group.add(hit);
      group.traverse((c) => { c.userData = { sensorId: id }; });
      interactiveMeshes.push(hit, led);
      anchors[id] = anchorWorld;
    };

    // 1. Rain Gauge
    const rainX = -2.65, rainZ = -1.45, rainY = terrainHeight(rainX, rainZ);
    const rainGrp = new THREE.Group(); rainGrp.position.set(rainX, rainY, rainZ);
    for (let i = 0; i < 3; i++) {
      const ang = (i * Math.PI * 2) / 3;
      const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.03, 0.92, 8), darkMetalMat);
      leg.position.set(Math.cos(ang) * 0.18, 0.42, Math.sin(ang) * 0.18);
      leg.rotation.z = Math.cos(ang) * 0.24; leg.rotation.x = -Math.sin(ang) * 0.24;
      rainGrp.add(leg);
    }
    const rBody = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.42, 20), whiteBoxMat); rBody.position.y = 0.95; rBody.castShadow = true;
    const rFunnel = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.17, 0.14, 20), new THREE.MeshStandardMaterial({ color: '#0ea5e9' })); rFunnel.position.y = 1.2;
    rainGrp.add(rBody, rFunnel);
    registerSensor('rain', rainGrp, [0, 1.48, 0], '#0ea5e9', new THREE.Vector3(rainX, rainY + 1.48, rainZ));
    world.add(rainGrp);

    // 2. Water Level Sensor + radar rings
    const wBaseX = 1.68, wBaseZ = 1.05, wBaseY = terrainHeight(wBaseX, wBaseZ);
    const waterGrp = new THREE.Group(); waterGrp.position.set(wBaseX, wBaseY, wBaseZ);
    const wPad = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.12, 0.42), concreteMat); wPad.position.y = 0.06;
    const wPost = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.075, 1.65, 12), darkMetalMat); wPost.position.y = 0.85; wPost.castShadow = true;
    const wArm = new THREE.Mesh(new THREE.BoxGeometry(1.38, 0.09, 0.12), steelMat); wArm.position.set(-0.62, 1.62, 0); wArm.castShadow = true;
    const wHead = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.24, 0.28), new THREE.MeshStandardMaterial({ color: '#1d4ed8' })); wHead.position.set(-1.14, 1.48, 0);
    const wHorn = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.13, 0.18, 16), steelMat); wHorn.position.set(-1.14, 1.28, 0);
    waterGrp.add(wPad, wPost, wArm, wHead, wHorn);
    registerSensor('water', waterGrp, [-1.14, 1.78, 0], '#2563eb', new THREE.Vector3(wBaseX - 1.14, wBaseY + 1.78, wBaseZ));
    world.add(waterGrp);

    const sonarRings: THREE.Mesh[] = [];
    for (let i = 0; i < 3; i++) {
      const sr = new THREE.Mesh(
        new THREE.RingGeometry(0.12, 0.17, 24),
        new THREE.MeshBasicMaterial({ color: '#38bdf8', side: THREE.DoubleSide, transparent: true, opacity: 0.65 })
      );
      sr.rotation.x = -Math.PI / 2;
      sr.position.set(wBaseX - 1.14, 1.8, wBaseZ);
      world.add(sr);
      sonarRings.push(sr);
    }

    // 3. Soil Moisture Probe (on front cutaway!)
    const soilX = -1.05, soilZ = D / 2 + 0.06, soilY = 1.08;
    const soilGrp = new THREE.Group(); soilGrp.position.set(soilX, soilY, soilZ);
    const sBox = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.28, 0.18), new THREE.MeshStandardMaterial({ color: '#16a34a' })); sBox.position.set(0, 0.26, 0.02);
    const sLid = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.18, 0.03), whiteBoxMat); sLid.position.set(0, 0.26, 0.11);
    soilGrp.add(sBox, sLid);
    const soilProngMat = new THREE.MeshStandardMaterial({ color: '#e2e8f0', emissive: '#0ea5e9', emissiveIntensity: 0.0, metalness: 0.6 });
    [-0.1, 0, 0.1].forEach((ox) => {
      const prong = new THREE.Mesh(new THREE.CylinderGeometry(0.024, 0.016, 0.72, 8), soilProngMat);
      prong.position.set(ox, -0.2, 0);
      soilGrp.add(prong);
    });
    registerSensor('soil', soilGrp, [0, 0.62, 0.02], '#16a34a', new THREE.Vector3(soilX, soilY + 0.62, soilZ));
    world.add(soilGrp);

    // 4. Slope Tilt Sensor (physically leans downhill!)
    const tiltX = -2.25, tiltZ = 0.65, tiltY = terrainHeight(tiltX, tiltZ);
    const tiltBase = new THREE.Group(); tiltBase.position.set(tiltX, tiltY, tiltZ);
    tiltBase.add(new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.28, 0.14, 16), concreteMat));
    world.add(tiltBase);
    const tiltPivot = new THREE.Group(); tiltPivot.position.set(tiltX, tiltY + 0.1, tiltZ);
    const tPipe = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.065, 1.05, 12), new THREE.MeshStandardMaterial({ color: '#f59e0b' })); tPipe.position.y = 0.52; tPipe.castShadow = true;
    const tHead = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.26, 0.26), new THREE.MeshStandardMaterial({ color: '#d97706' })); tHead.position.y = 0.96; tHead.castShadow = true;
    tiltPivot.add(tPipe, tHead);
    registerSensor('tilt', tiltPivot, [0, 1.32, 0], '#d97706', new THREE.Vector3(tiltX, tiltY + 1.42, tiltZ));
    world.add(tiltPivot);

    // 5. Ground Shift Extensometer (pier B & rod visibly stretch apart during Landslide!)
    const dispX = -1.15, dispZ = -0.3, dispY = terrainHeight(dispX, dispZ);
    const dispGrp = new THREE.Group(); dispGrp.position.set(dispX, dispY, dispZ);
    const pierA = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.28, 0.24), concreteMat); pierA.position.set(-0.36, 0.12, 0);
    const pierB = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.28, 0.24), concreteMat); pierB.position.set(0.36, 0.06, 0);
    const dHouse = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.18, 0.22), new THREE.MeshStandardMaterial({ color: '#ea580c' })); dHouse.position.set(-0.36, 0.32, 0);
    const dRod = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.032, 0.78, 10), steelMat); dRod.rotation.z = Math.PI / 2; dRod.position.set(0, 0.28, 0);
    dispGrp.add(pierA, pierB, dHouse, dRod);
    registerSensor('disp', dispGrp, [-0.15, 0.62, 0], '#ea580c', new THREE.Vector3(dispX - 0.15, dispY + 0.62, dispZ));
    world.add(dispGrp);

    // 6. Quake & Vibration Seismometer (bolted to bedrock!)
    const quakeX = 0.65, quakeZ = D / 2 + 0.08, quakeY = 0.28;
    const quakeGrp = new THREE.Group(); quakeGrp.position.set(quakeX, quakeY, quakeZ);
    const qPlinth = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.12, 0.3), concreteMat); qPlinth.position.y = -0.14;
    const qBody = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.3, 0.24), new THREE.MeshStandardMaterial({ color: '#7e22ce', roughness: 0.32 })); qBody.castShadow = true;
    const qCap = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.13, 0.1, 16), steelMat); qCap.position.y = 0.19;
    quakeGrp.add(qPlinth, qBody, qCap);
    registerSensor('quake', quakeGrp, [0, 0.48, 0.02], '#9333ea', new THREE.Vector3(quakeX, quakeY + 0.48, quakeZ));
    world.add(quakeGrp);

    // 7. Solar Signal Relay Tower
    const hubX = -3.45, hubZ = 1.25, hubY = terrainHeight(hubX, hubZ);
    const hubGrp = new THREE.Group(); hubGrp.position.set(hubX, hubY, hubZ);
    hubGrp.add(new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.14, 0.62), concreteMat));
    const hMast = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.12, 2.2, 12), steelMat); hMast.position.y = 1.1; hMast.castShadow = true;
    const hBattery = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.42, 0.26), whiteBoxMat); hBattery.position.set(0.18, 0.65, 0);
    const solarPanel = new THREE.Mesh(new THREE.BoxGeometry(1.08, 0.06, 0.68), new THREE.MeshStandardMaterial({ map: solarTex, roughness: 0.2, metalness: 0.55 }));
    solarPanel.position.set(0.28, 1.38, 0); solarPanel.rotation.z = -0.34; solarPanel.castShadow = true;
    const ant1 = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.024, 0.72, 8), darkMetalMat); ant1.position.set(-0.18, 2.38, 0.12);
    const ant2 = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.024, 0.55, 8), darkMetalMat); ant2.position.set(0.16, 2.3, -0.1);
    hubGrp.add(hMast, hBattery, solarPanel, ant1, ant2);
    registerSensor('hub', hubGrp, [0, 2.48, 0], '#0f766e', new THREE.Vector3(hubX, hubY + 2.48, hubZ));
    world.add(hubGrp);

    // Floating Broadcast Pulse Rings expanding from Tower antenna when alerting citizens!
    const towerWaves: THREE.Mesh[] = [];
    for (let i = 0; i < 3; i++) {
      const tw = new THREE.Mesh(
        new THREE.RingGeometry(0.25, 0.34, 36),
        new THREE.MeshBasicMaterial({ color: '#ef4444', side: THREE.DoubleSide, transparent: true, opacity: 0 })
      );
      tw.position.set(hubX, hubY + 2.55, hubZ);
      tw.rotation.x = Math.PI / 2;
      world.add(tw);
      towerWaves.push(tw);
    }

    sensorAnchorsRef.current = anchors;
    const hubTop = anchors.hub;

    // Wireless signal arcs + traveling data packets from every sensor -> tower
    const pulseDots: { mesh: THREE.Mesh; curve: THREE.QuadraticBezierCurve3; sensorId: string; offset: number; lineMat: THREE.LineBasicMaterial }[] = [];
    (['rain', 'water', 'soil', 'tilt', 'disp', 'quake'] as const).forEach((id, idx) => {
      const start = anchors[id];
      const mid = start.clone().lerp(hubTop, 0.5);
      mid.y += 1.05;
      const curve = new THREE.QuadraticBezierCurve3(start, mid, hubTop);
      const lineMat = new THREE.LineBasicMaterial({ color: '#0f766e', transparent: true, opacity: 0.24 });
      world.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(curve.getPoints(28)), lineMat));

      const dot = new THREE.Mesh(new THREE.SphereGeometry(0.08, 10, 10), new THREE.MeshBasicMaterial({ color: '#14b8a6' }));
      world.add(dot);
      pulseDots.push({ mesh: dot, curve, sensorId: id, offset: idx * 0.16, lineMat });
    });

    // Rain streaks
    const rainCount = 340;
    const rainPositions = new Float32Array(rainCount * 3);
    for (let i = 0; i < rainCount; i++) {
      rainPositions[i * 3] = (seededRand(i * 3 + 1) - 0.5) * 10;
      rainPositions[i * 3 + 1] = 2 + seededRand(i * 3 + 2) * 6.5;
      rainPositions[i * 3 + 2] = (seededRand(i * 3 + 3) - 0.5) * 6;
    }
    const rainGeo = new THREE.BufferGeometry();
    rainGeo.setAttribute('position', new THREE.BufferAttribute(rainPositions, 3));
    const rainPoints = new THREE.Points(rainGeo, new THREE.PointsMaterial({ color: '#38bdf8', size: 0.12, transparent: true, opacity: 0 }));
    world.add(rainPoints);

    // Expanding seismic rings from bedrock
    const quakeRings: THREE.Mesh[] = [];
    for (let i = 0; i < 4; i++) {
      const qr = new THREE.Mesh(
        new THREE.RingGeometry(0.32, 0.5, 48),
        new THREE.MeshBasicMaterial({ color: '#a855f7', side: THREE.DoubleSide, transparent: true, opacity: 0 })
      );
      qr.rotation.x = -Math.PI / 2;
      qr.position.set(0.65, 0.45, 0.3);
      world.add(qr);
      quakeRings.push(qr);
    }

    // Raycasting
    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    const updateHover = (e: PointerEvent) => {
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(interactiveMeshes, false);
      if (hits.length > 0) {
        const sid = hits[0].object.userData?.sensorId as string | undefined;
        if (sid) {
          hoveredIdRef.current = sid;
          renderer.domElement.style.cursor = 'pointer';
          setHoveredInfo({ id: sid, x: e.clientX - rect.left, y: e.clientY - rect.top });
          return;
        }
      }
      hoveredIdRef.current = null;
      renderer.domElement.style.cursor = 'grab';
      setHoveredInfo(null);
    };
    const onLeave = () => { hoveredIdRef.current = null; setHoveredInfo(null); };
    const onClick = (e: PointerEvent) => {
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(interactiveMeshes, false);
      if (hits.length > 0) {
        const sid = hits[0].object.userData?.sensorId as string | undefined;
        if (sid) {
          setSelectedId(sid);
          const anchor = anchors[sid];
          if (anchor) {
            const offset = sid === 'quake' || sid === 'soil' ? new THREE.Vector3(1.6, 1.3, 3.8) : new THREE.Vector3(2.8, 2.0, 3.5);
            focusTargetRef.current = { target: anchor.clone().add(new THREE.Vector3(0, -0.25, 0)), pos: anchor.clone().add(offset) };
          }
        }
      }
    };
    renderer.domElement.addEventListener('pointermove', updateHover);
    renderer.domElement.addEventListener('pointerleave', onLeave);
    renderer.domElement.addEventListener('pointerdown', onClick);

    const onResize = () => {
      if (!container) return;
      const w = container.clientWidth || 860, h = container.clientHeight || 520;
      camera.aspect = w / h; camera.updateProjectionMatrix(); renderer.setSize(w, h);
    };
    window.addEventListener('resize', onResize);

    // ── Main Real-Time Physics & Signal Animation Loop ──
    let frameId = 0;
    let labelTick = 0;
    const clock = new THREE.Clock();
    const alertCol = new THREE.Color('#ef4444');
    const watchCol = new THREE.Color('#f59e0b');
    const drySoilTint = new THREE.Color('#ffffff');
    const wetSoilTint = new THREE.Color('#6b5b4e');
    const projected = new THREE.Vector3();

    const animate = () => {
      frameId = requestAnimationFrame(animate);
      const t = clock.getElapsedTime();
      const hz = hazardRef.current;
      const p = intensityRef.current; // 0..1 continuous!
      const curSel = selectedIdRef.current;
      const curHov = hoveredIdRef.current;

      const bgHex = themeRef.current === 'dark' ? '#101713' : '#dcecf4';
      (scene.background as THREE.Color).set(bgHex);
      if (scene.fog instanceof THREE.FogExp2) scene.fog.color.set(bgHex);

      if (focusTargetRef.current) {
        camera.position.lerp(focusTargetRef.current.pos, 0.08);
        controls.target.lerp(focusTargetRef.current.target, 0.08);
        if (camera.position.distanceTo(focusTargetRef.current.pos) < 0.08) focusTargetRef.current = null;
      }

      // 1. FLOOD physics: river rises proportionally from 0.45 -> 1.15, floods town above 0.65!
      const floodAmt = hz === 'FLOOD' ? p : 0;
      waterTex.offset.y -= 0.004 + floodAmt * 0.016;
      riverMesh.position.y += (0.45 + floodAmt * 0.68 - riverMesh.position.y) * 0.1;
      riverMat.color.lerp(new THREE.Color(floodAmt > 0.5 ? '#0284c7' : '#38bdf8'), 0.08);
      floodSheetMat.opacity += (Math.max(0, (floodAmt - 0.62) * 1.65) - floodSheetMat.opacity) * 0.08;
      floodSheet.position.y = terrainHeight(2.5, 0) + 0.04 + Math.max(0, floodAmt - 0.62) * 0.3;

      // Radar beam measures shorter gap as river rises
      const waterTopY = riverMesh.position.y + 0.5;
      sonarRings.forEach((sr, i) => {
        const phase = (t * (0.7 + floodAmt * 1.2) + i * 0.33) % 1;
        const startY = wBaseY + 1.2;
        sr.position.y = startY - phase * Math.max(0.22, startY - waterTopY);
        const sc = 0.65 + phase * 1.3;
        sr.scale.set(sc, sc, 1);
        const m = sr.material as THREE.MeshBasicMaterial;
        m.opacity = (1 - phase) * (0.4 + floodAmt * 0.55);
        m.color.set(floodAmt >= 0.62 ? '#ef4444' : floodAmt >= 0.3 ? '#f59e0b' : '#38bdf8');
      });

      // Soil darkens & probe prongs glow blue with saturation
      const wetAmt = hz === 'QUAKE' ? 0 : p;
      strataMat.color.lerp(wetSoilTint.clone().lerp(drySoilTint, 1 - wetAmt), 0.08);
      soilProngMat.emissiveIntensity = wetAmt * 1.25;

      // 2. LANDSLIDE physics: pole tilts, crack widens, pier pulls away, mud debris slides!
      const slideAmt = hz === 'LANDSLIDE' ? p : 0;
      tiltPivot.rotation.z += (-slideAmt * 0.48 - tiltPivot.rotation.z) * 0.1;
      pierB.position.x = 0.36 + slideAmt * 0.34;
      dRod.scale.y = 1 + slideAmt * 0.44;
      dRod.position.x = slideAmt * 0.17;
      crackMesh.scale.x = 1 + slideAmt * 3.2;
      crackMat.opacity = Math.max(
        slideAmt > 0.15 ? 0.25 + slideAmt * 0.7 : 0,
        hz === 'QUAKE' && p > 0.2 ? 0.2 + p * 0.65 * (0.6 + Math.sin(t * 14) * 0.4) : 0
      );
      debris.forEach((d) => {
        if (slideAmt > 0.55) {
          d.mesh.visible = true;
          const u = (t * (0.4 + slideAmt * 0.5) + d.phase) % 1;
          const dx = -2.1 + u * 2.2;
          d.mesh.position.set(dx, terrainHeight(dx, d.startZ) + 0.08, d.startZ);
          d.mesh.rotation.x += 0.1; d.mesh.rotation.z -= 0.08;
        } else {
          d.mesh.visible = false;
        }
      });

      // 3. EARTHQUAKE physics: ground shakes, houses rattle, seismic wave rings expand!
      const quakeAmt = hz === 'QUAKE' ? p : 0;
      if (quakeAmt > 0.05) {
        const amp = quakeAmt * 0.14;
        world.position.x = Math.sin(t * 48) * amp;
        world.position.z = Math.cos(t * 41) * amp * 0.75;
        houses.forEach((h, idx) => { h.rotation.z = Math.sin(t * 38 + idx) * quakeAmt * 0.08; });
      } else {
        world.position.x *= 0.8; world.position.z *= 0.8;
        houses.forEach((h) => { h.rotation.z *= 0.8; });
      }
      quakeRings.forEach((qr, i) => {
        const m = qr.material as THREE.MeshBasicMaterial;
        if (quakeAmt > 0.1) {
          const ph = (t * (0.55 + quakeAmt * 0.6) + i * 0.25) % 1;
          qr.scale.set(0.5 + ph * (6 + quakeAmt * 4.5), 0.5 + ph * (6 + quakeAmt * 4.5), 1);
          m.opacity = (1 - ph) * quakeAmt * 0.85;
        } else {
          m.opacity = 0;
        }
      });

      // Rain falls proportionally to Flood/Landslide intensity
      const rMat = rainPoints.material as THREE.PointsMaterial;
      const rainAmt = hz === 'QUAKE' ? 0 : p;
      rMat.opacity += (rainAmt * 0.9 - rMat.opacity) * 0.1;
      if (rainAmt > 0.05) {
        const pos = rainGeo.attributes.position as THREE.BufferAttribute;
        for (let i = 0; i < rainCount; i++) {
          let y = pos.getY(i) - (0.08 + rainAmt * 0.22);
          if (y < 1.1) y = 7.8;
          pos.setY(i, y);
        }
        pos.needsUpdate = true;
      }

      // Sensor beacons + colors match live reading status
      SENSORS.forEach((s) => {
        const mat = beaconMats[s.id], ring = ringMeshes[s.id];
        if (!mat || !ring) return;
        const st = getLiveReading(s.id, hz, p);
        const targetCol = st.alert ? alertCol : st.watch ? watchCol : new THREE.Color(s.color);
        mat.color.lerp(targetCol, 0.15);
        mat.emissive.lerp(targetCol, 0.15);
        mat.emissiveIntensity = st.alert ? 1.25 + Math.sin(t * 9) * 0.6 : st.watch ? 1.0 : s.id === curHov || s.id === curSel ? 1.15 : 0.5;
        const sc = s.id === curHov ? 1.65 : s.id === curSel ? 1.38 : st.alert ? 1.25 + Math.sin(t * 7) * 0.25 : 0.9;
        ring.scale.set(sc, sc, 1);
        (ring.material as THREE.MeshBasicMaterial).color.copy(targetCol);
      });

      // Signal packets fly faster & turn orange/red when sensors send warnings!
      pulseDots.forEach((pd) => {
        const st = getLiveReading(pd.sensorId, hz, p);
        const speed = st.alert ? 1.15 : st.watch ? 0.6 : 0.24;
        const u = (t * speed + pd.offset) % 1;
        pd.mesh.position.copy(pd.curve.getPoint(u));
        const col = st.alert ? '#ef4444' : st.watch ? '#f59e0b' : '#14b8a6';
        (pd.mesh.material as THREE.MeshBasicMaterial).color.set(col);
        pd.lineMat.color.set(col);
        pd.lineMat.opacity = st.alert ? 0.65 : st.watch ? 0.42 : 0.22;
        pd.mesh.scale.setScalar(st.alert ? 1.55 : st.watch ? 1.2 : 0.88);
      });

      // Tower broadcasts alert waves outward when severity >= 62%!
      towerWaves.forEach((tw, i) => {
        const m = tw.material as THREE.MeshBasicMaterial;
        if (p >= 0.62) {
          const ph = (t * 0.85 + i * 0.33) % 1;
          tw.scale.set(0.7 + ph * 6.5, 0.7 + ph * 6.5, 1);
          m.opacity = (1 - ph) * 0.75;
        } else {
          m.opacity = 0;
        }
      });

      controls.update();
      renderer.render(scene, camera);

      labelTick++;
      if (labelTick % 3 === 0) {
        const cw = container.clientWidth || 860, ch = container.clientHeight || 520;
        setLabelPositions(
          SENSORS.map((s) => {
            const anchor = anchors[s.id];
            if (!anchor) return { id: s.id, x: 0, y: 0, visible: false };
            projected.copy(anchor).add(new THREE.Vector3(0, 0.34, 0));
            projected.project(camera);
            const visible = projected.z < 1 && projected.x > -1.04 && projected.x < 1.04 && projected.y > -1.04 && projected.y < 1.04;
            return { id: s.id, x: (projected.x * 0.5 + 0.5) * cw, y: (-projected.y * 0.5 + 0.5) * ch, visible };
          })
        );
      }
    };
    animate();

    return () => {
      cancelAnimationFrame(frameId);
      renderer.domElement.removeEventListener('pointermove', updateHover);
      renderer.domElement.removeEventListener('pointerleave', onLeave);
      renderer.domElement.removeEventListener('pointerdown', onClick);
      window.removeEventListener('resize', onResize);
      controls.dispose();
      grassTex.dispose(); strataTex.dispose(); solarTex.dispose(); waterTex.dispose();
      renderer.dispose();
    };
  }, []);

  const activeSensor = SENSORS.find((s) => s.id === selectedId) || SENSORS[0];
  const hoveredSensor = hoveredInfo ? SENSORS.find((s) => s.id === hoveredInfo.id) : null;
  const pct = Math.round(intensity * 100);

  // Live 4-step detection pipeline state
  const step1On = intensity >= 0.08;
  const step2On = intensity >= 0.28;
  const step3On = intensity >= 0.45;
  const step4On = intensity >= 0.62;

  return (
    <div className="sui-container">
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12, marginBottom: 14 }}>
        <div>
          <h1 style={{ margin: 0, fontSize: 26, fontWeight: 800, letterSpacing: '-0.02em' }}>3D Live Simulation</h1>
          <div style={{ fontSize: 14, color: 'var(--sui-text-soft)', marginTop: 2 }}>
            Watch the disaster happen · See sensors detect &amp; send alerts live
          </div>
        </div>

        <div style={{ display: 'flex', gap: 8 }}>
          <button type="button" className="sui-btn sui-btn-soft" style={{ padding: '7px 13px', fontSize: 12.5 }} onClick={() => setShowLabels((v) => !v)}>
            {showLabels ? 'Hide labels' : 'Show labels'}
          </button>
          <button type="button" className="sui-btn sui-btn-soft" style={{ padding: '7px 13px', fontSize: 12.5 }} onClick={resetCamera}>
            Reset view
          </button>
        </div>
      </div>

      {/* 3D Canvas Card */}
      <div className="sui-3d-wrap" style={{ position: 'relative' }}>
        <div ref={mountRef} className="sui-3d-canvas" style={{ height: 480 }} />

        {/* Live 3D Pin Labels WITH LIVE VALUES */}
        {showLabels && (
          <div className="sui-3d-labels-layer" style={{ bottom: 112 }}>
            {labelPositions.map((lp) => {
              if (!lp.visible) return null;
              const s = SENSORS.find((x) => x.id === lp.id);
              if (!s) return null;
              const st = getLiveReading(s.id, hazard, intensity);
              return (
                <button
                  key={s.id}
                  type="button"
                  className={`sui-3d-pin ${selectedId === s.id ? 'active' : ''} ${st.alert ? 'alert' : st.watch ? 'watch' : ''}`}
                  style={{ left: lp.x, top: lp.y }}
                  onClick={() => focusSensor(s.id)}
                  onMouseEnter={() => setHoveredInfo({ id: s.id, x: lp.x, y: lp.y })}
                  onMouseLeave={() => setHoveredInfo(null)}
                >
                  <span>{s.icon}</span>
                  <span>{s.shortLabel}</span>
                  <span style={{ opacity: 0.78 }}>{st.value}</span>
                </button>
              );
            })}
          </div>
        )}

        {/* Instant Hover Tooltip */}
        {hoveredSensor && hoveredInfo && (
          <div
            className="sui-3d-tooltip"
            style={{ left: Math.min(Math.max(hoveredInfo.x + 18, 16), 540), top: Math.max(hoveredInfo.y - 14, 16) }}
          >
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10, marginBottom: 4 }}>
              <strong style={{ fontSize: 13.5 }}>{hoveredSensor.icon} {hoveredSensor.name}</strong>
              <span className={`sui-pill ${getLiveReading(hoveredSensor.id, hazard, intensity).alert ? 'critical' : getLiveReading(hoveredSensor.id, hazard, intensity).watch ? 'watch' : 'safe'}`} style={{ fontSize: 11 }}>
                {getLiveReading(hoveredSensor.id, hazard, intensity).value}
              </span>
            </div>
            <div style={{ fontSize: 12.5, color: 'var(--sui-text-soft)', lineHeight: 1.35 }}>
              {hoveredSensor.howItWorks}
            </div>
          </div>
        )}

        {/* Playable Simulation Bar inside Footer */}
        <div className="sui-3d-simbar">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 10 }}>
            <div className="sui-seg-group">
              {([
                ['FLOOD', '🌊 Flood'],
                ['LANDSLIDE', '⛰️ Landslide'],
                ['QUAKE', '⚡ Quake'],
              ] as const).map(([key, label]) => (
                <button
                  key={key}
                  type="button"
                  className={`sui-seg-btn ${hazard === key ? 'active' : ''}`}
                  onClick={() => { setHazard(key); setIntensity(0); setPlaying(false); }}
                >
                  {label}
                </button>
              ))}
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <button
                type="button"
                className="sui-btn sui-btn-primary"
                style={{ padding: '7px 16px', fontSize: 13 }}
                onClick={() => (playing ? setPlaying(false) : startDemo())}
              >
                {playing ? (
                  <>
                    <span className="sui-live-pulse" />
                    <span>Pause</span>
                  </>
                ) : (
                  <span>{intensity >= 0.98 ? '↻ Replay 3D Demo' : '▶ Play 3D Demo'}</span>
                )}
              </button>

              <button type="button" className="sui-btn sui-btn-soft" style={{ padding: '7px 13px', fontSize: 13 }} onClick={resetAll}>
                Reset
              </button>
            </div>
          </div>

          {/* Continuous Severity Slider */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <span style={{ fontSize: 12.5, fontWeight: 700, color: 'var(--sui-text-soft)', whiteSpace: 'nowrap' }}>
              {hazard === 'FLOOD' ? 'Rain & Water' : hazard === 'LANDSLIDE' ? 'Rain & Slope' : 'Quake Power'}
            </span>
            <input
              type="range"
              min={0}
              max={100}
              step={1}
              value={pct}
              onChange={(e) => { setPlaying(false); setIntensity(Number(e.target.value) / 100); }}
              style={{ flex: 1, accentColor: pct >= 62 ? '#dc2626' : pct >= 30 ? '#d97706' : '#0f766e', cursor: 'pointer' }}
            />
            <span className={`sui-pill ${pct >= 62 ? 'critical' : pct >= 30 ? 'watch' : 'safe'}`} style={{ minWidth: 52, justifyContent: 'center' }}>
              {pct}%
            </span>
          </div>
        </div>
      </div>

      {/* Live 4-Step Flow Strip: Physical -> Detect -> Send -> Alert! */}
      <div className="sui-flow-strip">
        <div className={`sui-flow-step ${step1On ? 'on' : ''}`}>
          <span className="sui-flow-num">1</span>
          <div>
            <strong>{hazard === 'FLOOD' ? 'Water rises' : hazard === 'LANDSLIDE' ? 'Hill shifts' : 'Ground shakes'}</strong>
            <div className="sui-flow-sub">{step1On ? `Intensity ${pct}%` : 'Waiting'}</div>
          </div>
        </div>
        <div className={`sui-flow-step ${step2On ? 'on warn' : ''}`}>
          <span className="sui-flow-num">2</span>
          <div>
            <strong>Sensors detect</strong>
            <div className="sui-flow-sub">{step2On ? 'Reading spike!' : 'Watching'}</div>
          </div>
        </div>
        <div className={`sui-flow-step ${step3On ? 'on warn' : ''}`}>
          <span className="sui-flow-num">3</span>
          <div>
            <strong>Signal sent</strong>
            <div className="sui-flow-sub">{step3On ? 'Racing to tower' : 'Idle'}</div>
          </div>
        </div>
        <div className={`sui-flow-step ${step4On ? 'on danger' : ''}`}>
          <span className="sui-flow-num">4</span>
          <div>
            <strong>Alert broadcast!</strong>
            <div className="sui-flow-sub">{step4On ? 'Phones notified ✓' : 'Standby'}</div>
          </div>
        </div>
      </div>

      {/* Selected Sensor Card */}
      <div className="sui-3d-detail">
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
            <span className="sui-3d-icon-orb" style={{ background: `${activeSensor.color}18`, color: activeSensor.color }}>
              {activeSensor.icon}
            </span>
            <div>
              <div style={{ fontSize: 19, fontWeight: 800 }}>{activeSensor.name}</div>
              <div style={{ fontSize: 13.5, color: 'var(--sui-text-soft)' }}>
                {activeSensor.placement} · Checks <strong>{activeSensor.checks}</strong>
              </div>
            </div>
          </div>

          <span className={`sui-pill ${getLiveReading(activeSensor.id, hazard, intensity).alert ? 'critical' : getLiveReading(activeSensor.id, hazard, intensity).watch ? 'watch' : 'safe'}`} style={{ fontSize: 14 }}>
            {getLiveReading(activeSensor.id, hazard, intensity).value}
          </span>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 10 }}>
          <div className="sui-3d-issue-box">
            <strong>How it works:</strong> {activeSensor.howItWorks}
          </div>
          <div className="sui-3d-issue-box">
            <strong>When there&apos;s an issue:</strong> {activeSensor.whenIssue}
          </div>
        </div>
      </div>
    </div>
  );
};

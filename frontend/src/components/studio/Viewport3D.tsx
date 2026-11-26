import React, { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { useStudio } from '../../context/StudioContext';
import { api } from '../../services/api';
import { 
  Box, 
  Grid3X3, 
  Rotate3d, 
  Sun, 
  Maximize2, 
  Download, 
  RefreshCw,
  Camera,
  Layers,
  Sparkles
} from 'lucide-react';

export const Viewport3D: React.FC = () => {
  const { activeProject, currentJob, isGenerating } = useStudio();
  const mountRef = useRef<HTMLDivElement | null>(null);

  // Viewport states
  const [wireframe, setWireframe] = useState<boolean>(false);
  const [showGrid, setShowGrid] = useState<boolean>(true);
  const [autoRotate, setAutoRotate] = useState<boolean>(true);
  const [lightingPreset, setLightingPreset] = useState<'studio' | 'night' | 'retro'>('studio');

  // Three.js instances ref
  const threeRef = useRef<{
    scene: THREE.Scene;
    camera: THREE.PerspectiveCamera;
    renderer: THREE.WebGLRenderer;
    gridHelper: THREE.GridHelper;
    group: THREE.Group;
    materials: THREE.MeshStandardMaterial[];
    dirLight: THREE.DirectionalLight;
    hemiLight: THREE.HemisphereLight;
    animId?: number;
  } | null>(null);

  useEffect(() => {
    const container = mountRef.current;
    if (!container) return;

    const width = container.clientWidth;
    const height = container.clientHeight;

    // 1. Scene
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x060913); // dark studio navy

    // 2. Camera
    const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 1000);
    camera.position.set(12, 14, 16);
    camera.lookAt(0, 0, 0);

    // 3. Renderer
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    container.appendChild(renderer.domElement);

    // 4. Lights
    const hemiLight = new THREE.HemisphereLight(0xffffff, 0x1e293b, 1.2);
    hemiLight.position.set(0, 20, 0);
    scene.add(hemiLight);

    const dirLight = new THREE.DirectionalLight(0x38bdf8, 2.0); // subtle cyan tint
    dirLight.position.set(10, 20, 10);
    dirLight.castShadow = true;
    dirLight.shadow.mapSize.width = 1024;
    dirLight.shadow.mapSize.height = 1024;
    scene.add(dirLight);

    // 5. Ground Grid
    const gridHelper = new THREE.GridHelper(24, 24, 0x38bdf8, 0x1e293b);
    gridHelper.position.y = -0.01;
    scene.add(gridHelper);

    // 6. Level Voxel Group
    const group = new THREE.Group();
    scene.add(group);

    const materials: THREE.MeshStandardMaterial[] = [];

    // Build procedural retro level voxel geometry
    const boxGeo = new THREE.BoxGeometry(1, 1, 1);
    const gridSize = 10;

    for (let x = -gridSize / 2; x < gridSize / 2; x++) {
      for (let z = -gridSize / 2; z < gridSize / 2; z++) {
        const isWall = x === -gridSize / 2 || x === gridSize / 2 - 1 || z === -gridSize / 2 || z === gridSize / 2 - 1;
        const isPillar = (x % 3 === 0 && z % 3 === 0 && !isWall);
        const height = isWall ? 1.8 : isPillar ? 1.4 : 0.2;
        const yPos = height / 2;

        const color = isWall ? 0x0284c7 : isPillar ? 0x8b5cf6 : 0x1e293b;
        const roughness = isWall ? 0.7 : 0.9;
        const metalness = isWall ? 0.2 : 0.05;

        const mat = new THREE.MeshStandardMaterial({
          color,
          roughness,
          metalness,
          wireframe,
        });
        materials.push(mat);

        const mesh = new THREE.Mesh(boxGeo, mat);
        mesh.position.set(x + 0.5, yPos, z + 0.5);
        mesh.scale.set(0.96, height, 0.96);
        mesh.castShadow = true;
        mesh.receiveShadow = true;
        group.add(mesh);
      }
    }

    threeRef.current = {
      scene,
      camera,
      renderer,
      gridHelper,
      group,
      materials,
      dirLight,
      hemiLight,
    };

    // 7. Animation Loop with Interactive Orbit
    let angle = 0;
    const animate = () => {
      const animId = requestAnimationFrame(animate);
      if (threeRef.current) {
        threeRef.current.animId = animId;
        if (autoRotate) {
          angle += 0.005;
          group.rotation.y = angle;
        }
        renderer.render(scene, camera);
      }
    };
    animate();

    // 8. Resize Handler
    const handleResize = () => {
      if (!container || !threeRef.current) return;
      const w = container.clientWidth;
      const h = container.clientHeight;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      if (threeRef.current?.animId) {
        cancelAnimationFrame(threeRef.current.animId);
      }
      renderer.dispose();
      if (container.contains(renderer.domElement)) {
        container.removeChild(renderer.domElement);
      }
    };
  }, []);

  // Sync Wireframe Toggle
  useEffect(() => {
    if (!threeRef.current) return;
    threeRef.current.materials.forEach((mat) => {
      mat.wireframe = wireframe;
    });
  }, [wireframe]);

  // Sync Grid Toggle
  useEffect(() => {
    if (!threeRef.current) return;
    threeRef.current.gridHelper.visible = showGrid;
  }, [showGrid]);

  // Sync Lighting Preset
  useEffect(() => {
    if (!threeRef.current) return;
    const { dirLight, hemiLight } = threeRef.current;
    if (lightingPreset === 'studio') {
      dirLight.color.setHex(0x38bdf8);
      dirLight.intensity = 2.0;
      hemiLight.color.setHex(0xffffff);
    } else if (lightingPreset === 'night') {
      dirLight.color.setHex(0xa855f7);
      dirLight.intensity = 1.2;
      hemiLight.color.setHex(0x0f172a);
    } else if (lightingPreset === 'retro') {
      dirLight.color.setHex(0xf59e0b);
      dirLight.intensity = 2.4;
      hemiLight.color.setHex(0xfde68a);
    }
  }, [lightingPreset]);

  // Camera Presets
  const setCameraPreset = (preset: 'iso' | 'top' | 'front') => {
    if (!threeRef.current) return;
    const { camera } = threeRef.current;
    if (preset === 'iso') {
      camera.position.set(12, 14, 16);
    } else if (preset === 'top') {
      camera.position.set(0, 22, 0.01);
    } else if (preset === 'front') {
      camera.position.set(0, 6, 20);
    }
    camera.lookAt(0, 0, 0);
  };

  const glbUrl = activeProject ? api.getGlbDownloadUrl(activeProject.id) : null;

  return (
    <div className="relative flex-1 h-full bg-[#060913] flex flex-col overflow-hidden select-none">
      {/* Top Floating Viewport Unified Toolbar (Non-overlapping Flex Container) */}
      <div className="absolute top-4 left-4 right-4 z-20 flex items-center justify-between pointer-events-none">
        {/* Left Toolbar Controls */}
        <div className="flex items-center space-x-1.5 bg-slate-900/90 backdrop-blur-md px-3 py-1.5 rounded-xl border border-slate-800 text-xs shadow-xl pointer-events-auto">
          <button
            onClick={() => setWireframe(!wireframe)}
            className={`px-2.5 py-1 rounded-lg transition-colors flex items-center space-x-1.5 ${
              wireframe ? 'bg-sky-500/20 text-sky-400 font-bold border border-sky-500/30' : 'text-slate-400 hover:text-white'
            }`}
            title="Toggle Wireframe Shader"
          >
            <Box className="w-3.5 h-3.5" />
            <span>Wireframe</span>
          </button>

          <button
            onClick={() => setShowGrid(!showGrid)}
            className={`px-2.5 py-1 rounded-lg transition-colors flex items-center space-x-1.5 ${
              showGrid ? 'bg-sky-500/20 text-sky-400 font-bold border border-sky-500/30' : 'text-slate-400 hover:text-white'
            }`}
            title="Toggle Ground Plane Grid"
          >
            <Grid3X3 className="w-3.5 h-3.5" />
            <span>Grid</span>
          </button>

          <button
            onClick={() => setAutoRotate(!autoRotate)}
            className={`px-2.5 py-1 rounded-lg transition-colors flex items-center space-x-1.5 ${
              autoRotate ? 'bg-purple-500/20 text-purple-400 font-bold border border-purple-500/30' : 'text-slate-400 hover:text-white'
            }`}
            title="Toggle Orbit Auto-Rotation"
          >
            <Rotate3d className="w-3.5 h-3.5" />
            <span>{autoRotate ? 'Orbiting' : 'Paused'}</span>
          </button>

          <div className="w-px h-4 bg-slate-800 mx-1" />

          {/* Camera Views */}
          <button
            onClick={() => setCameraPreset('iso')}
            className="px-2 py-1 text-slate-400 hover:text-white rounded"
            title="Isometric View"
          >
            Iso
          </button>
          <button
            onClick={() => setCameraPreset('top')}
            className="px-2 py-1 text-slate-400 hover:text-white rounded"
            title="Top-down Ortho View"
          >
            Top
          </button>
        </div>

        {/* Right Toolbar Controls */}
        <div className="flex items-center space-x-2 pointer-events-auto">
          <div className="bg-slate-900/90 backdrop-blur-md px-2 py-1 rounded-xl border border-slate-800 flex items-center space-x-1 text-xs shadow-xl">
            <Sun className="w-3.5 h-3.5 text-amber-400 ml-1" />
            <select
              value={lightingPreset}
              onChange={(e) => setLightingPreset(e.target.value as any)}
              className="bg-transparent text-slate-300 text-xs focus:outline-none cursor-pointer pr-1"
            >
              <option value="studio" className="bg-slate-900">Studio Cyan</option>
              <option value="night" className="bg-slate-900">Catacomb Violet</option>
              <option value="retro" className="bg-slate-900">Warm Amber Torch</option>
            </select>
          </div>

          {currentJob?.status === 'completed' && glbUrl ? (
            <a
              href={glbUrl}
              download={`${activeProject?.name || 'retroforge'}_scene.glb`}
              className="flex items-center space-x-1.5 bg-sky-600 hover:bg-sky-500 text-white px-3.5 py-1.5 rounded-xl text-xs font-semibold shadow-lg shadow-sky-600/20 transition-all active:scale-[0.98]"
              title="Download verified binary GLB level scene"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Export GLB</span>
            </a>
          ) : (
            <button
              disabled
              className="flex items-center space-x-1.5 bg-slate-900/90 backdrop-blur-md text-slate-500 border border-slate-800 px-3 py-1.5 rounded-xl text-xs font-medium cursor-not-allowed opacity-75 shadow-xl"
              title="Generate a baseline or AI level first to build scene.glb"
            >
              <Download className="w-3.5 h-3.5 opacity-50" />
              <span>Export GLB (Generate First)</span>
            </button>
          )}
        </div>
      </div>

      {/* Main 3D WebGL Canvas Mount */}
      <div ref={mountRef} className="w-full h-full relative cursor-grab active:cursor-grabbing" />

      {/* Generation Overlay Spinner */}
      {isGenerating && (
        <div className="absolute inset-0 bg-slate-950/80 backdrop-blur-md flex flex-col items-center justify-center space-y-3 z-30">
          <RefreshCw className="w-10 h-10 text-sky-400 animate-spin" />
          <h4 className="text-sm font-bold text-white tracking-tight">
            Synthesizing 3D Voxel Heightfield &amp; Surface Relief...
          </h4>
          <p className="text-xs text-slate-400 font-mono">
            Stage: {currentJob?.stage || 'Computing Sobel Normals'}
          </p>
        </div>
      )}

      {/* Bottom Viewport Coordinate Footer */}
      <div className="absolute bottom-3 left-4 right-4 z-20 flex items-center justify-between text-[10px] text-slate-400 font-mono pointer-events-none">
        <div className="bg-slate-950/90 backdrop-blur px-2.5 py-1 rounded-md border border-slate-800 text-slate-300">
          Provenance: <span className="text-amber-400 font-semibold">
            In-Browser Demonstration Scene (Client-side GLB rendering deferred to Stage 04)
          </span>
          {currentJob?.status === 'completed' && glbUrl && (
            <span className="ml-2 text-emerald-400 font-bold">
              • Backend scene.glb Ready for Export
            </span>
          )}
        </div>
        <div className="bg-slate-950/90 backdrop-blur px-2.5 py-1 rounded-md border border-slate-800 text-slate-300">
          Demo Voxel Rig • 60 FPS
        </div>
      </div>
    </div>
  );
};

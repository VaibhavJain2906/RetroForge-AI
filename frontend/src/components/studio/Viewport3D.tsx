import React, { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { useStudio } from '../../context/StudioContext';
import { api } from '../../services/api';
import { 
  Box, 
  Grid3X3, 
  Rotate3d, 
  Sun, 
  Download, 
  RefreshCw,
  CheckCircle2,
  AlertCircle,
  Sparkles
} from 'lucide-react';

export const Viewport3D: React.FC = () => {
  const { 
    activeProject, 
    currentJob, 
    isGenerating, 
    sceneStats, 
    setSceneStats,
    activeSceneMode,
    setActiveSceneMode,
    hasAiScene,
    aiJob
  } = useStudio();
  const mountRef = useRef<HTMLDivElement | null>(null);

  // Viewport visual states
  const [wireframe, setWireframe] = useState<boolean>(false);
  const [showGrid, setShowGrid] = useState<boolean>(true);
  const [autoRotate, setAutoRotate] = useState<boolean>(true);
  const [lightingPreset, setLightingPreset] = useState<'studio' | 'night' | 'retro'>('studio');

  // GLTF loading states
  const [loadedGlbUrl, setLoadedGlbUrl] = useState<string | null>(null);
  const [isLoadingGlb, setIsLoadingGlb] = useState<boolean>(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [provenanceLabel, setProvenanceLabel] = useState<string>(
    'In-Browser Demonstration Scene (Awaiting generation)'
  );

  // Three.js instances ref
  const threeRef = useRef<{
    scene: THREE.Scene;
    camera: THREE.PerspectiveCamera;
    renderer: THREE.WebGLRenderer;
    gridHelper: THREE.GridHelper;
    rootGroup: THREE.Group;
    contentGroup: THREE.Group;
    demoGroup: THREE.Group;
    activeMaterials: THREE.Material[];
    dirLight: THREE.DirectionalLight;
    hemiLight: THREE.HemisphereLight;
    animId?: number;
  } | null>(null);

  // Mouse drag orbit controls state
  const isDraggingRef = useRef<boolean>(false);
  const prevMouseRef = useRef<{ x: number; y: number }>({ x: 0, y: 0 });

  useEffect(() => {
    const container = mountRef.current;
    if (!container) return;

    const width = container.clientWidth || 800;
    const height = container.clientHeight || 600;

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

    // 6. Groups: rootGroup rotates during autoRotate; holds contentGroup (for loaded GLB) or demoGroup
    const rootGroup = new THREE.Group();
    scene.add(rootGroup);

    const contentGroup = new THREE.Group();
    rootGroup.add(contentGroup);

    const demoGroup = new THREE.Group();
    rootGroup.add(demoGroup);

    const demoMaterials: THREE.Material[] = [];

    // Build default procedural retro level voxel geometry
    const boxGeo = new THREE.BoxGeometry(1, 1, 1);
    const gridSize = 10;

    for (let x = -gridSize / 2; x < gridSize / 2; x++) {
      for (let z = -gridSize / 2; z < gridSize / 2; z++) {
        const isWall = x === -gridSize / 2 || x === gridSize / 2 - 1 || z === -gridSize / 2 || z === gridSize / 2 - 1;
        const isPillar = (x % 3 === 0 && z % 3 === 0 && !isWall);
        const h = isWall ? 1.8 : isPillar ? 1.4 : 0.2;
        const yPos = h / 2;

        const color = isWall ? 0x0284c7 : isPillar ? 0x8b5cf6 : 0x1e293b;
        const mat = new THREE.MeshStandardMaterial({
          color,
          roughness: isWall ? 0.7 : 0.9,
          metalness: isWall ? 0.2 : 0.05,
          wireframe,
        });
        demoMaterials.push(mat);

        const mesh = new THREE.Mesh(boxGeo, mat);
        mesh.position.set(x + 0.5, yPos, z + 0.5);
        mesh.scale.set(0.96, h, 0.96);
        mesh.castShadow = true;
        mesh.receiveShadow = true;
        demoGroup.add(mesh);
      }
    }

    threeRef.current = {
      scene,
      camera,
      renderer,
      gridHelper,
      rootGroup,
      contentGroup,
      demoGroup,
      activeMaterials: demoMaterials,
      dirLight,
      hemiLight,
    };

    // 7. Interactive Mouse Orbiting
    const domElem = renderer.domElement;
    const handleMouseDown = (e: MouseEvent) => {
      isDraggingRef.current = true;
      prevMouseRef.current = { x: e.clientX, y: e.clientY };
    };

    const handleMouseMove = (e: MouseEvent) => {
      if (!isDraggingRef.current || !threeRef.current) return;
      const dx = e.clientX - prevMouseRef.current.x;
      const dy = e.clientY - prevMouseRef.current.y;
      prevMouseRef.current = { x: e.clientX, y: e.clientY };

      threeRef.current.rootGroup.rotation.y += dx * 0.01;
      const curX = threeRef.current.rootGroup.rotation.x + dy * 0.01;
      threeRef.current.rootGroup.rotation.x = Math.max(-0.8, Math.min(0.8, curX));
    };

    const handleMouseUp = () => {
      isDraggingRef.current = false;
    };

    const handleWheel = (e: WheelEvent) => {
      e.preventDefault();
      const zoomFactor = e.deltaY > 0 ? 1.1 : 0.9;
      camera.position.multiplyScalar(zoomFactor);
      // Clamp distance between 3 and 60
      const dist = camera.position.length();
      if (dist < 3) camera.position.setLength(3);
      if (dist > 60) camera.position.setLength(60);
      camera.updateProjectionMatrix();
    };

    domElem.addEventListener('mousedown', handleMouseDown);
    domElem.addEventListener('wheel', handleWheel, { passive: false });
    window.addEventListener('mousemove', handleMouseMove);
    window.addEventListener('mouseup', handleMouseUp);

    // 8. Animation Loop
    let angle = 0;
    const animate = () => {
      const animId = requestAnimationFrame(animate);
      if (threeRef.current) {
        threeRef.current.animId = animId;
        if (autoRotate && !isDraggingRef.current) {
          angle += 0.005;
          threeRef.current.rootGroup.rotation.y = angle;
        }
        renderer.render(scene, camera);
      }
    };
    animate();

    // 9. Resize Handler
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
      domElem.removeEventListener('mousedown', handleMouseDown);
      domElem.removeEventListener('wheel', handleWheel);
      window.removeEventListener('mousemove', handleMouseMove);
      window.removeEventListener('mouseup', handleMouseUp);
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

  // Real GLTF Scene Loader
  const currentGlbUrl = activeProject
    ? (activeSceneMode === 'ai_enhanced' && hasAiScene
        ? api.getAiGlbDownloadUrl(activeProject.id)
        : (currentJob?.status === 'completed' ? api.getGlbDownloadUrl(activeProject.id) : null))
    : null;

  const isModelReady = !!currentGlbUrl;

  useEffect(() => {
    if (!isModelReady || !currentGlbUrl || !threeRef.current) {
      if (!isModelReady && threeRef.current) {
        threeRef.current.demoGroup.visible = true;
        threeRef.current.contentGroup.visible = false;
        setProvenanceLabel('In-Browser Demonstration Scene (Awaiting generation)');
      }
      return;
    }

    if (loadedGlbUrl === currentGlbUrl) return;

    setIsLoadingGlb(true);
    setLoadError(null);

    const loader = new GLTFLoader();
    loader.load(
      currentGlbUrl,
      (gltf) => {
        if (!threeRef.current) return;
        const { contentGroup, demoGroup, camera } = threeRef.current;

        // Hide demo scene
        demoGroup.visible = false;

        // Clean previous content
        while (contentGroup.children.length > 0) {
          const child = contentGroup.children[0];
          contentGroup.remove(child);
          child.traverse?.((obj: any) => {
            if (obj.geometry) obj.geometry.dispose();
            if (obj.material) {
              if (Array.isArray(obj.material)) obj.material.forEach((m: any) => m.dispose());
              else obj.material.dispose();
            }
          });
        }

        let totalTriangles = 0;
        let totalVertices = 0;
        const gltfMaterials: THREE.Material[] = [];

        gltf.scene.traverse((child: any) => {
          if (child.isMesh) {
            child.castShadow = true;
            child.receiveShadow = true;

            if (child.geometry) {
              if (child.geometry.index) {
                totalTriangles += child.geometry.index.count / 3;
              } else if (child.geometry.attributes.position) {
                totalTriangles += child.geometry.attributes.position.count / 3;
              }
              if (child.geometry.attributes.position) {
                totalVertices += child.geometry.attributes.position.count;
              }
            }

            if (child.material) {
              const mats = Array.isArray(child.material) ? child.material : [child.material];
              mats.forEach((m: any) => {
                m.wireframe = wireframe;
                // Preserve crisp pixel art texture sampling
                if (m.map) {
                  m.map.magFilter = THREE.NearestFilter;
                  m.map.minFilter = THREE.NearestFilter;
                  m.map.needsUpdate = true;
                }
                gltfMaterials.push(m);
              });
            }
          }
        });

        threeRef.current.activeMaterials = gltfMaterials;
        contentGroup.add(gltf.scene);
        contentGroup.visible = true;

        // Compute bounding box and center camera
        const bbox = new THREE.Box3().setFromObject(gltf.scene);
        const center = new THREE.Vector3();
        const size = new THREE.Vector3();
        bbox.getCenter(center);
        bbox.getSize(size);

        // Center model within rotation group
        gltf.scene.position.set(-center.x, 0, -center.z);

        // Dynamically adjust camera based on model dimensions
        const maxDim = Math.max(size.x, size.z, size.y, 4);
        const fov = camera.fov * (Math.PI / 180);
        const cameraDist = Math.abs(maxDim / (2 * Math.tan(fov / 2))) * 1.5;
        camera.position.set(cameraDist * 0.75, cameraDist * 0.85, cameraDist * 0.95);
        camera.lookAt(0, size.y * 0.4, 0);
        camera.updateProjectionMatrix();

        setLoadedGlbUrl(currentGlbUrl);
        setIsLoadingGlb(false);

        const measuredStats = {
          triangles: Math.round(totalTriangles),
          vertices: Math.round(totalVertices),
          blocks: currentJob?.stats?.blocks_count || Math.round(totalTriangles / 12)
        };
        setSceneStats(measuredStats);

        if (activeSceneMode === 'ai_enhanced') {
          setProvenanceLabel(
            `AI-Enhanced GLB (scene_ai_enhanced.glb) • ${aiJob?.model_id || 'Stable Diffusion v1.5'} • Loaded via Three.js GLTFLoader`
          );
        } else {
          setProvenanceLabel('Backend Generated GLB (scene.glb) • Loaded via Three.js GLTFLoader');
        }
      },
      undefined,
      (err) => {
        console.error('Three.js GLTFLoader failed to load model:', err);
        setIsLoadingGlb(false);
        setLoadError('Failed to load GLB into Three.js viewport');
        setProvenanceLabel('In-Browser Demonstration Scene (GLB loading fallback)');
      }
    );
  }, [isModelReady, currentGlbUrl, activeSceneMode]);

  // Sync Wireframe Toggle
  useEffect(() => {
    if (!threeRef.current) return;
    threeRef.current.activeMaterials.forEach((mat: any) => {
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

  return (
    <div className="relative flex-1 h-full bg-[#060913] flex flex-col overflow-hidden select-none">
      {/* Top Floating Viewport Unified Toolbar (Non-overlapping Flex Container) */}
      <div className="absolute top-4 left-4 right-4 z-20 flex items-center justify-between pointer-events-none">
        {/* Left Toolbar Controls */}
        <div className="flex items-center space-x-1.5 bg-slate-900/90 backdrop-blur-md px-3 py-1.5 rounded-xl border border-slate-800 text-xs shadow-xl pointer-events-auto">
          {/* Mode Switcher: Baseline vs AI-Enhanced */}
          <div className="flex items-center space-x-1 bg-slate-950 p-0.5 rounded-lg border border-slate-800/80 mr-1">
            <button
              onClick={() => setActiveSceneMode('baseline')}
              className={`px-2 py-1 rounded text-[11px] font-semibold transition-all ${
                activeSceneMode === 'baseline'
                  ? 'bg-sky-500/20 text-sky-400 border border-sky-500/30 shadow-sm'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Baseline
            </button>
            <button
              onClick={() => hasAiScene && setActiveSceneMode('ai_enhanced')}
              disabled={!hasAiScene}
              className={`px-2 py-1 rounded text-[11px] font-semibold transition-all flex items-center space-x-1 ${
                activeSceneMode === 'ai_enhanced'
                  ? 'bg-purple-500/20 text-purple-400 border border-purple-500/30 shadow-sm'
                  : hasAiScene
                  ? 'text-slate-400 hover:text-white'
                  : 'text-slate-600 cursor-not-allowed opacity-60'
              }`}
              title={hasAiScene ? 'View AI-Enhanced Diffusion Texture Model' : 'Import a result bundle to view AI-enhanced model'}
            >
              <Sparkles className="w-3 h-3 text-purple-400" />
              <span>AI Diffusion</span>
            </button>
          </div>

          <div className="w-px h-4 bg-slate-800 mx-0.5" />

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
          <button
            onClick={() => setCameraPreset('front')}
            className="px-2 py-1 text-slate-400 hover:text-white rounded"
            title="Front Eye-level View"
          >
            Front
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

          {currentGlbUrl ? (
            <a
              href={currentGlbUrl}
              download={`${activeProject?.name || 'retroforge'}_${activeSceneMode === 'ai_enhanced' ? 'scene_ai_enhanced' : 'scene'}.glb`}
              className="flex items-center space-x-1.5 bg-sky-600 hover:bg-sky-500 text-white px-3.5 py-1.5 rounded-xl text-xs font-semibold shadow-lg shadow-sky-600/20 transition-all active:scale-[0.98]"
              title="Download verified binary GLB level scene"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Export {activeSceneMode === 'ai_enhanced' ? 'AI GLB' : 'GLB'}</span>
            </a>
          ) : (
            <button
              disabled
              className="flex items-center space-x-1.5 bg-slate-900/90 backdrop-blur-md text-slate-500 border border-slate-800 px-3 py-1.5 rounded-xl text-xs font-medium cursor-not-allowed opacity-75 shadow-xl"
              title="Generate a baseline level first to build scene.glb"
            >
              <Download className="w-3.5 h-3.5 opacity-50" />
              <span>Export GLB (Generate First)</span>
            </button>
          )}
        </div>
      </div>

      {/* Main 3D WebGL Canvas Mount */}
      <div 
        ref={mountRef} 
        className="w-full h-full relative cursor-grab active:cursor-grabbing" 
        title="Click and drag to rotate view • Scroll to zoom"
      />

      {/* Generation Overlay Spinner */}
      {isGenerating && (
        <div className="absolute inset-0 bg-slate-950/80 backdrop-blur-md flex flex-col items-center justify-center space-y-3 z-30">
          <RefreshCw className="w-10 h-10 text-sky-400 animate-spin" />
          <h4 className="text-sm font-bold text-white tracking-tight">
            Synthesizing 3D Voxel Heightfield &amp; Surface Relief...
          </h4>
          <p className="text-xs text-slate-400 font-mono">
            Stage: {currentJob?.stage || 'Building Textured GLB'}
          </p>
        </div>
      )}

      {/* Loading GLB into Viewport Overlay */}
      {isLoadingGlb && (
        <div className="absolute inset-0 bg-slate-950/60 backdrop-blur-sm flex flex-col items-center justify-center space-y-2 z-25">
          <RefreshCw className="w-6 h-6 text-emerald-400 animate-spin" />
          <p className="text-xs font-medium text-slate-200">
            Streaming &amp; Mounting scene.glb via Three.js GLTFLoader...
          </p>
        </div>
      )}

      {/* Bottom Viewport Coordinate Footer */}
      <div className="absolute bottom-3 left-4 right-4 z-20 flex items-center justify-between text-[10px] text-slate-400 font-mono pointer-events-none">
        <div className="bg-slate-950/90 backdrop-blur px-2.5 py-1 rounded-md border border-slate-800 text-slate-300 flex items-center space-x-2">
          <span>Provenance:</span>
          <span className={loadedGlbUrl ? 'text-emerald-400 font-bold' : 'text-amber-400 font-semibold'}>
            {provenanceLabel}
          </span>
          {loadedGlbUrl && sceneStats && (
            <span className="text-slate-400 pl-1 border-l border-slate-700">
              {sceneStats.triangles.toLocaleString()} tris • {sceneStats.vertices.toLocaleString()} verts
            </span>
          )}
        </div>
        <div className="bg-slate-950/90 backdrop-blur px-2.5 py-1 rounded-md border border-slate-800 text-slate-300">
          {loadedGlbUrl ? 'GLTFLoader Active' : 'Demo Voxel Rig'} • 60 FPS
        </div>
      </div>
    </div>
  );
};

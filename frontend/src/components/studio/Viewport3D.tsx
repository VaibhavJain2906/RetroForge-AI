import React, { useEffect, useRef, useState, useCallback } from 'react';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { useStudio } from '../../context/StudioContext';
import { api } from '../../services/api';
import {
  Box,
  Grid3X3,
  Rotate3d,
  Sun,
  Download,
  RefreshCw,
  Sparkles,
  Maximize2,
  Lock,
  Unlock,
  Compass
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
    aiJob,
    depthStatus,
    propsList,
    propInstances,
    previewPropId,
    previewPropVariant
  } = useStudio();
  const mountRef = useRef<HTMLDivElement | null>(null);

  // Viewport visual states
  const [wireframe, setWireframe] = useState<boolean>(false);
  const [showGrid, setShowGrid] = useState<boolean>(true);
  const [autoRotate, setAutoRotate] = useState<boolean>(false);
  const [fixedCameraMode, setFixedCameraMode] = useState<boolean>(true);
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
    controls: OrbitControls;
    gridHelper: THREE.GridHelper;
    rootGroup: THREE.Group;
    contentGroup: THREE.Group;
    propsGroup: THREE.Group;
    demoGroup: THREE.Group;
    activeMaterials: THREE.Material[];
    keyLight: THREE.DirectionalLight;
    fillLight: THREE.DirectionalLight;
    topLight: THREE.DirectionalLight;
    hemiLight: THREE.HemisphereLight;
    animId?: number;
  } | null>(null);

  // Model bounding box framing ref for presets
  const modelFramingRef = useRef<{
    worldCenter: THREE.Vector3;
    maxDim: number;
    size: THREE.Vector3;
  }>({
    worldCenter: new THREE.Vector3(0, 1.2, 0),
    maxDim: 12,
    size: new THREE.Vector3(10, 2, 10)
  });

  // Camera & Framing refs for Prop Preview <-> Terrain Restoration
  const terrainOffsetRef = useRef<THREE.Vector3>(new THREE.Vector3(0, 0, 0));
  const savedTerrainCameraRef = useRef<{
    position: THREE.Vector3;
    target: THREE.Vector3;
    framing: { worldCenter: THREE.Vector3; maxDim: number; size: THREE.Vector3 };
  } | null>(null);
  const prevPreviewPropIdRef = useRef<string | null>(null);
  const propPreviewFramedRef = useRef<string | null>(null);
  const terrainCountsRef = useRef<{ triangles: number; vertices: number; blocks: number }>({
    triangles: 0,
    vertices: 0,
    blocks: 0,
  });
  const propCountsRef = useRef<{ triangles: number; vertices: number }>({ triangles: 0, vertices: 0 });

  // Track whether initial camera framing has been applied
  const initialFramingAppliedRef = useRef<boolean>(false);

  // Camera Presets handler
  const applyCameraPreset = useCallback((preset: 'iso' | 'top' | 'front' | 'fit') => {
    if (!threeRef.current) return;
    const { camera, controls } = threeRef.current;
    const { worldCenter, maxDim } = modelFramingRef.current;

    controls.target.copy(worldCenter);

    if (preset === 'iso' || preset === 'fit') {
      const dist = maxDim * 1.5;
      camera.position.set(worldCenter.x + dist * 0.75, worldCenter.y + dist * 0.65, worldCenter.z + dist * 0.75);
    } else if (preset === 'top') {
      const dist = maxDim * 1.7;
      camera.position.set(worldCenter.x, worldCenter.y + dist, worldCenter.z + 0.001);
    } else if (preset === 'front') {
      const dist = maxDim * 1.6;
      camera.position.set(worldCenter.x, worldCenter.y + maxDim * 0.35, worldCenter.z + dist);
    }

    camera.updateProjectionMatrix();
    controls.update();
  }, []);

  // 1. Initialize Three.js Scene and Controls
  useEffect(() => {
    const container = mountRef.current;
    if (!container) return;

    const width = container.clientWidth || 800;
    const height = container.clientHeight || 600;

    // A. Scene
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x060913); // dark studio navy

    // B. Camera
    const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 1000);
    camera.position.set(12, 12, 14);

    // C. Renderer with professional ACESFilmic Tone Mapping
    const renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: true,
      powerPreference: 'high-performance'
    });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.15;
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    container.appendChild(renderer.domElement);

    // D. OrbitControls (solves auto-rotate bug & enables smooth pan, zoom, orbit)
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.autoRotate = autoRotate;
    controls.autoRotateSpeed = 1.8;
    controls.minDistance = 2;
    controls.maxDistance = 120;
    controls.maxPolarAngle = Math.PI / 2 + 0.05; // Prevent camera from flipping under floor
    controls.target.set(0, 1.2, 0);
    controls.update();

    // E. Balanced Three-Point Lighting Setup (reveals texture details without washing out colors)
    const hemiLight = new THREE.HemisphereLight(0xffffff, 0x334155, 1.2);
    hemiLight.position.set(0, 30, 0);
    scene.add(hemiLight);

    const keyLight = new THREE.DirectionalLight(0xfff5eb, 1.8); // Warm key sunlight
    keyLight.position.set(15, 25, 15);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.width = 2048;
    keyLight.shadow.mapSize.height = 2048;
    keyLight.shadow.bias = -0.0005;
    scene.add(keyLight);

    const fillLight = new THREE.DirectionalLight(0xdbeafe, 1.0); // Soft cool fill light for shadow walls
    fillLight.position.set(-15, 12, -15);
    scene.add(fillLight);

    const topLight = new THREE.DirectionalLight(0xffffff, 0.7); // Top detail accent
    topLight.position.set(0, 20, 10);
    scene.add(topLight);

    // F. Ground Grid
    const gridHelper = new THREE.GridHelper(24, 24, 0x38bdf8, 0x1e293b);
    gridHelper.position.y = -0.01;
    scene.add(gridHelper);

    // G. Scene Groups
    const rootGroup = new THREE.Group();
    scene.add(rootGroup);

    const contentGroup = new THREE.Group();
    rootGroup.add(contentGroup);

    const propsGroup = new THREE.Group();
    rootGroup.add(propsGroup);

    const demoGroup = new THREE.Group();
    rootGroup.add(demoGroup);

    // Default procedural demo geometry
    const demoMaterials: THREE.Material[] = [];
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
      controls,
      gridHelper,
      rootGroup,
      contentGroup,
      propsGroup,
      demoGroup,
      activeMaterials: demoMaterials,
      keyLight,
      fillLight,
      topLight,
      hemiLight,
    };

    // H. Dedicated Animation Loop with OrbitControls.update()
    const animate = () => {
      const animId = requestAnimationFrame(animate);
      if (threeRef.current) {
        threeRef.current.animId = animId;
        threeRef.current.controls.update();
        threeRef.current.renderer.render(threeRef.current.scene, threeRef.current.camera);
      }
    };
    animate();

    // I. Window Telemetry API for automated Playwright inspection
    if (typeof window !== 'undefined') {
      (window as any).__RETROFORGE_VIEWPORT__ = {
        getCameraState: () => {
          if (!threeRef.current) return null;
          const { camera, controls } = threeRef.current;
          return {
            position: [camera.position.x, camera.position.y, camera.position.z],
            target: [controls.target.x, controls.target.y, controls.target.z],
            quaternion: [camera.quaternion.x, camera.quaternion.y, camera.quaternion.z, camera.quaternion.w],
            matrix: camera.matrix.toArray(),
            autoRotate: controls.autoRotate,
            hasAiScene: hasAiScene,
            loadedGlbUrl: loadedGlbUrl
          };
        },
        setCameraPreset: (preset: 'iso' | 'top' | 'front' | 'fit') => {
          applyCameraPreset(preset);
        },
        setAutoRotate: (val: boolean) => {
          setAutoRotate(val);
        }
      };
    }

    // J. Window & Container Resize Handler
    const handleResize = () => {
      if (!container || !threeRef.current) return;
      const w = container.clientWidth;
      const h = container.clientHeight;
      if (w <= 0 || h <= 0) return;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    window.addEventListener('resize', handleResize);
    const resizeObserver = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(handleResize) : null;
    resizeObserver?.observe(container);

    return () => {
      window.removeEventListener('resize', handleResize);
      resizeObserver?.disconnect();
      if (threeRef.current?.animId) {
        cancelAnimationFrame(threeRef.current.animId);
      }
      controls.dispose();
      renderer.dispose();
      if (container.contains(renderer.domElement)) {
        container.removeChild(renderer.domElement);
      }
      if (typeof window !== 'undefined') {
        delete (window as any).__RETROFORGE_VIEWPORT__;
      }
    };
  }, []);

  // 2. Synchronize Auto-Rotate directly with OrbitControls
  useEffect(() => {
    if (threeRef.current?.controls) {
      threeRef.current.controls.autoRotate = autoRotate;
    }
  }, [autoRotate]);

  // 3. Real GLTF Scene Loader with THREE.Box3 Centering & Ground Alignment
  const previewProp = previewPropId ? propsList.find((p) => p.id === previewPropId) : undefined;
  const currentGlbUrl = activeProject
    ? (previewProp && previewProp.mesh_url
      ? (previewPropVariant && previewPropVariant !== 'original'
        ? api.getPropVariantMeshUrl(activeProject.id, previewProp.id, previewPropVariant)
        : api.getPropMeshUrl(activeProject.id, previewProp.id))
      : (activeSceneMode === 'learned_depth' && depthStatus?.has_learned_glb
        ? api.getLearnedGlbUrl(activeProject.id)
        : (activeSceneMode === 'ai_enhanced' && hasAiScene
          ? api.getAiGlbDownloadUrl(activeProject.id)
          : (currentJob?.status === 'completed' ? api.getGlbDownloadUrl(activeProject.id) : null))))
    : null;

  const isModelReady = !!currentGlbUrl;

  // Save & restore terrain camera state across individual prop preview transitions
  useEffect(() => {
    const prev = prevPreviewPropIdRef.current;
    prevPreviewPropIdRef.current = previewPropId;
    if (!threeRef.current) return;
    const { camera, controls } = threeRef.current;

    if (!prev && previewPropId) {
      savedTerrainCameraRef.current = {
        position: camera.position.clone(),
        target: controls.target.clone(),
        framing: {
          worldCenter: modelFramingRef.current.worldCenter.clone(),
          maxDim: modelFramingRef.current.maxDim,
          size: modelFramingRef.current.size.clone(),
        },
      };
      controls.minDistance = 0.4;
      camera.near = 0.05;
      camera.updateProjectionMatrix();
    } else if (prev && !previewPropId) {
      controls.minDistance = 2;
      camera.near = 0.1;
      camera.updateProjectionMatrix();
    }
  }, [previewPropId]);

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
        const { contentGroup, demoGroup, controls, camera } = threeRef.current;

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
                if (m.map) {
                  m.map.magFilter = THREE.NearestFilter;
                  m.map.minFilter = THREE.NearestFilter;
                  m.map.generateMipmaps = false;
                  m.map.colorSpace = THREE.SRGBColorSpace;
                  m.map.needsUpdate = true;
                }
                gltfMaterials.push(m);
              });
            }
          }
        });

        threeRef.current.activeMaterials = gltfMaterials;

        // Apply canonical coordinate orientation for TripoSR props during preview
        const displayRoot = new THREE.Group();
        if (previewProp && (previewProp.model_id || '').toLowerCase().includes('triposr')) {
          gltf.scene.quaternion.set(-0.5, -0.5, -0.5, 0.5);
        }
        displayRoot.add(gltf.scene);
        contentGroup.add(displayRoot);
        contentGroup.visible = true;

        const bbox = new THREE.Box3().setFromObject(displayRoot);
        const center = new THREE.Vector3();
        const size = new THREE.Vector3();
        bbox.getCenter(center);
        bbox.getSize(size);

        // Center horizontally and align base to ground plane (y = 0)
        displayRoot.position.set(-center.x, -bbox.min.y, -center.z);

        if (previewProp) {
          const propMaxDim = Math.max(size.x, size.y, size.z, 0.8) * 1.8;
          modelFramingRef.current = {
            worldCenter: new THREE.Vector3(0, size.y * 0.5, 0),
            maxDim: propMaxDim,
            size,
          };
          // Preserve camera, lighting, orientation, and scale when switching LOD variants of the same prop
          if (propPreviewFramedRef.current !== previewProp.id) {
            applyCameraPreset('iso');
            propPreviewFramedRef.current = previewProp.id;
          }
        } else {
          propPreviewFramedRef.current = null;
          terrainOffsetRef.current.set(-center.x, 0, -center.z);
          if (threeRef.current.propsGroup) {
            threeRef.current.propsGroup.position.copy(terrainOffsetRef.current);
          }

          const worldCenter = new THREE.Vector3(0, size.y * 0.4, 0);
          const maxDim = Math.max(size.x, size.y, size.z, 6);
          modelFramingRef.current = { worldCenter, maxDim, size };

          if (savedTerrainCameraRef.current) {
            camera.position.copy(savedTerrainCameraRef.current.position);
            controls.target.copy(savedTerrainCameraRef.current.target);
            controls.update();
            savedTerrainCameraRef.current = null;
          } else if (!initialFramingAppliedRef.current || !fixedCameraMode) {
            applyCameraPreset('iso');
            initialFramingAppliedRef.current = true;
          } else {
            controls.target.copy(worldCenter);
            controls.update();
          }
        }

        setLoadedGlbUrl(currentGlbUrl);
        setIsLoadingGlb(false);

        const tris = Math.round(totalTriangles);
        const verts = Math.round(totalVertices);
        if (previewProp) {
          setSceneStats({
            triangles: tris,
            vertices: verts,
            terrainTriangles: 0,
            propTriangles: tris,
          });
          setProvenanceLabel(
            `Prop Preview (${previewProp.name} · ${previewPropVariant || 'original'}) • ${previewProp.provenance} • ${previewProp.model_id || 'N/A'}`
          );
        } else {
          terrainCountsRef.current = {
            triangles: tris,
            vertices: verts,
            blocks: currentJob?.stats?.blocks_count || Math.round(tris / 12),
          };
          const pTris = propCountsRef.current.triangles;
          const pVerts = propCountsRef.current.vertices;
          setSceneStats({
            triangles: tris + pTris,
            vertices: verts + pVerts,
            terrainTriangles: tris,
            propTriangles: pTris,
            blocks: terrainCountsRef.current.blocks,
          });

          if (activeSceneMode === 'learned_depth') {
            setProvenanceLabel(
              `Learned Relative Depth GLB (scene_learned_depth.glb) • Depth Anything V2 Small • Tangent Normals`
            );
          } else if (activeSceneMode === 'ai_enhanced') {
            setProvenanceLabel(
              `AI-Enhanced GLB (scene_ai_enhanced.glb) • ${aiJob?.model_id || 'runwayml/stable-diffusion-v1-5'} • Loaded via Three.js GLTFLoader`
            );
          } else {
            setProvenanceLabel('Backend Generated GLB (scene.glb) • Sobel Pseudo-Relief • Loaded via Three.js GLTFLoader');
          }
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
  }, [isModelReady, currentGlbUrl, activeSceneMode, previewPropId, applyCameraPreset, fixedCameraMode]);

  // 3b. Render placed Prop Instances in the 3D scene (hidden during individual prop preview)
  useEffect(() => {
    if (!threeRef.current) return;
    const { propsGroup } = threeRef.current;
    while (propsGroup.children.length > 0) {
      propsGroup.remove(propsGroup.children[0]);
    }
    if (!activeProject || previewPropId || propInstances.length === 0) {
      propsGroup.visible = false;
      propCountsRef.current = { triangles: 0, vertices: 0 };
      if (!previewPropId && terrainCountsRef.current.triangles > 0) {
        setSceneStats({
          triangles: terrainCountsRef.current.triangles,
          vertices: terrainCountsRef.current.vertices,
          terrainTriangles: terrainCountsRef.current.triangles,
          propTriangles: 0,
          blocks: terrainCountsRef.current.blocks,
        });
      }
      return;
    }

    propsGroup.visible = true;
    propsGroup.position.copy(terrainOffsetRef.current);
    const loader = new GLTFLoader();
    let cancelled = false;
    let accumTris = 0;
    let accumVerts = 0;

    propInstances.forEach((inst) => {
      const prop = propsList.find((p) => p.id === inst.prop_id);
      if (!prop || !prop.mesh_url) return;
      loader.load(api.getPropMeshUrl(activeProject.id, prop.id), (gltf) => {
        if (cancelled || !threeRef.current) return;
        const raw = gltf.scene;
        raw.traverse((c: any) => {
          if (c.isMesh && c.geometry) {
            if (c.geometry.index) accumTris += c.geometry.index.count / 3;
            else if (c.geometry.attributes.position) accumTris += c.geometry.attributes.position.count / 3;
            if (c.geometry.attributes.position) accumVerts += c.geometry.attributes.position.count;
          }
        });

        const orientedGroup = new THREE.Group();
        if ((prop.model_id || '').toLowerCase().includes('triposr')) {
          raw.quaternion.set(-0.5, -0.5, -0.5, 0.5);
        }
        orientedGroup.add(raw);

        const box = new THREE.Box3().setFromObject(orientedGroup);
        const size = new THREE.Vector3();
        box.getSize(size);
        const maxDim = Math.max(size.x, size.y, size.z, 1e-4);
        const normScale = 1.0 / maxDim;
        const yOffset = inst.ground_aligned ? -box.min.y * normScale * inst.scale_y : 0.0;

        orientedGroup.scale.set(normScale * inst.scale_x, normScale * inst.scale_y, normScale * inst.scale_z);
        orientedGroup.position.set(inst.pos_x, inst.pos_y + yOffset, inst.pos_z);
        orientedGroup.rotation.set(
          THREE.MathUtils.degToRad(inst.rot_x),
          THREE.MathUtils.degToRad(inst.rot_y),
          THREE.MathUtils.degToRad(inst.rot_z)
        );
        threeRef.current.propsGroup.add(orientedGroup);

        const pTris = Math.round(accumTris);
        const pVerts = Math.round(accumVerts);
        propCountsRef.current = { triangles: pTris, vertices: pVerts };
        if (terrainCountsRef.current.triangles > 0) {
          setSceneStats({
            triangles: terrainCountsRef.current.triangles + pTris,
            vertices: terrainCountsRef.current.vertices + pVerts,
            terrainTriangles: terrainCountsRef.current.triangles,
            propTriangles: pTris,
            blocks: terrainCountsRef.current.blocks,
          });
        }
      });
    });

    return () => {
      cancelled = true;
    };
  }, [activeProject, propInstances, propsList, previewPropId, setSceneStats]);

  // 4. Sync Wireframe Toggle
  useEffect(() => {
    if (!threeRef.current) return;
    threeRef.current.activeMaterials.forEach((mat: any) => {
      mat.wireframe = wireframe;
    });
  }, [wireframe]);

  // 5. Sync Grid Toggle
  useEffect(() => {
    if (!threeRef.current) return;
    threeRef.current.gridHelper.visible = showGrid;
  }, [showGrid]);

  // 6. Sync Lighting Presets (TASK 3: Balanced lighting revealing texture details)
  useEffect(() => {
    if (!threeRef.current) return;
    const { keyLight, fillLight, topLight, hemiLight, renderer } = threeRef.current;

    if (lightingPreset === 'studio') {
      keyLight.color.setHex(0xfff5eb);
      keyLight.intensity = 1.8;
      fillLight.color.setHex(0xdbeafe);
      fillLight.intensity = 1.0;
      topLight.intensity = 0.7;
      hemiLight.color.setHex(0xffffff);
      hemiLight.groundColor.setHex(0x334155);
      hemiLight.intensity = 1.2;
      renderer.toneMappingExposure = 1.15;
    } else if (lightingPreset === 'night') {
      keyLight.color.setHex(0xa855f7); // Deep catacomb violet
      keyLight.intensity = 1.4;
      fillLight.color.setHex(0x38bdf8); // Cyan fill
      fillLight.intensity = 0.8;
      topLight.intensity = 0.4;
      hemiLight.color.setHex(0x1e1b4b);
      hemiLight.groundColor.setHex(0x0f172a);
      hemiLight.intensity = 0.9;
      renderer.toneMappingExposure = 1.05;
    } else if (lightingPreset === 'retro') {
      keyLight.color.setHex(0xf59e0b); // Warm amber torchlight
      keyLight.intensity = 2.0;
      fillLight.color.setHex(0xf97316);
      fillLight.intensity = 0.9;
      topLight.intensity = 0.6;
      hemiLight.color.setHex(0xfef3c7);
      hemiLight.groundColor.setHex(0x451a03);
      hemiLight.intensity = 1.3;
      renderer.toneMappingExposure = 1.20;
    }
  }, [lightingPreset]);

  return (
    <div className="relative flex-1 h-full bg-[#171918] flex flex-col overflow-hidden select-none">
      {/* Top Floating Viewport Unified Toolbar (Non-overlapping Flex Container) */}
      <div className="absolute top-3 left-3 right-3 z-20 flex flex-wrap items-center justify-between gap-2 pointer-events-none">
        {/* Left Toolbar Controls */}
        <div className="flex flex-wrap items-center gap-1 bg-slate-900/90 backdrop-blur-md px-2.5 py-1 rounded border border-slate-800 text-xs shadow-xl pointer-events-auto">
          {/* Mode Switcher: Baseline vs AI-Enhanced */}
          <div className="flex items-center space-x-1 bg-slate-950 p-0.5 rounded-lg border border-slate-800/80 mr-1">
            <button
              onClick={() => setActiveSceneMode('baseline')}
              className={`px-2 py-1 rounded text-[11px] font-semibold transition-all ${activeSceneMode === 'baseline'
                ? 'bg-sky-500/20 text-sky-400 border border-sky-500/30 shadow-sm'
                : 'text-slate-400 hover:text-white'
                }`}
            >
              Baseline
            </button>
            <button
              onClick={() => hasAiScene && setActiveSceneMode('ai_enhanced')}
              disabled={!hasAiScene}
              className={`px-2 py-1 rounded text-[11px] font-semibold transition-all flex items-center space-x-1 ${activeSceneMode === 'ai_enhanced'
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
            <button
              onClick={() => depthStatus?.has_learned_glb && setActiveSceneMode('learned_depth')}
              disabled={!depthStatus?.has_learned_glb}
              className={`px-2 py-1 rounded text-[11px] font-semibold transition-all flex items-center space-x-1 ${activeSceneMode === 'learned_depth'
                ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30 shadow-sm'
                : depthStatus?.has_learned_glb
                  ? 'text-slate-400 hover:text-white'
                  : 'text-slate-600 cursor-not-allowed opacity-60'
                }`}
              title={depthStatus?.has_learned_glb ? 'View Learned Depth 3D Scene' : 'Import depth results to view learned normal scene'}
            >
              <Compass className="w-3 h-3 text-amber-400" />
              <span>Learned Depth</span>
            </button>
          </div>

          <div className="w-px h-4 bg-slate-800 mx-0.5" />

          {/* Wireframe Shader Toggle */}
          <button
            onClick={() => setWireframe(!wireframe)}
            className={`px-2 py-1 rounded-lg transition-colors flex items-center space-x-1.5 ${wireframe ? 'bg-sky-500/20 text-sky-400 font-bold border border-sky-500/30' : 'text-slate-400 hover:text-white'
              }`}
            title="Toggle Wireframe Shader"
          >
            <Box className="w-3.5 h-3.5" />
            <span>Wireframe</span>
          </button>

          {/* Ground Grid Toggle */}
          <button
            onClick={() => setShowGrid(!showGrid)}
            className={`px-2 py-1 rounded-lg transition-colors flex items-center space-x-1.5 ${showGrid ? 'bg-sky-500/20 text-sky-400 font-bold border border-sky-500/30' : 'text-slate-400 hover:text-white'
              }`}
            title="Toggle Ground Plane Grid"
          >
            <Grid3X3 className="w-3.5 h-3.5" />
            <span>Grid</span>
          </button>

          {/* Auto-Rotation Control (TASK 1: Pauses and Resumes OrbitControls immediately) */}
          <button
            onClick={() => setAutoRotate(!autoRotate)}
            className={`px-2 py-1 rounded-lg transition-colors flex items-center space-x-1.5 ${autoRotate ? 'bg-purple-500/20 text-purple-400 font-bold border border-purple-500/30' : 'text-slate-400 hover:text-white'
              }`}
            title={autoRotate ? 'Click to Pause Camera Auto-Rotation' : 'Click to Enable Camera Auto-Rotation'}
          >
            <Rotate3d className="w-3.5 h-3.5" />
            <span>{autoRotate ? 'Orbiting' : 'Paused'}</span>
          </button>

          {/* TASK 6: Fixed Comparison Mode Toggle */}
          <button
            onClick={() => {
              const next = !fixedCameraMode;
              setFixedCameraMode(next);
              if (next) setAutoRotate(false);
            }}
            className={`px-2 py-1 rounded-lg transition-colors flex items-center space-x-1.5 ${fixedCameraMode ? 'bg-amber-500/20 text-amber-400 font-semibold border border-amber-500/30' : 'text-slate-400 hover:text-white'
              }`}
            title="Lock camera position for reproducible baseline vs AI texture comparison"
          >
            {fixedCameraMode ? <Lock className="w-3.5 h-3.5 text-amber-400" /> : <Unlock className="w-3.5 h-3.5" />}
            <span>{fixedCameraMode ? 'Fixed Compare' : 'Free Camera'}</span>
          </button>

          <div className="w-px h-4 bg-slate-800 mx-1" />

          {/* TASK 2: Reliable Camera Presets */}
          <button
            onClick={() => applyCameraPreset('iso')}
            className="px-2 py-1 text-slate-400 hover:text-white rounded hover:bg-slate-800"
            title="Isometric View"
          >
            Iso
          </button>
          <button
            onClick={() => applyCameraPreset('top')}
            className="px-2 py-1 text-slate-400 hover:text-white rounded hover:bg-slate-800"
            title="Top-down Ortho View"
          >
            Top
          </button>
          <button
            onClick={() => applyCameraPreset('front')}
            className="px-2 py-1 text-slate-400 hover:text-white rounded hover:bg-slate-800"
            title="Front Eye-level View"
          >
            Front
          </button>
          <button
            onClick={() => applyCameraPreset('fit')}
            className="px-2 py-1 text-slate-400 hover:text-white rounded hover:bg-slate-800 flex items-center space-x-1"
            title="Reset & Fit Scene to Bounding Box"
          >
            <Maximize2 className="w-3 h-3" />
            <span>Fit</span>
          </button>
        </div>

        {/* Right Toolbar Controls */}
        <div className="flex items-center space-x-2 pointer-events-auto">
          {/* Lighting Presets */}
          <div className="bg-slate-900/90 backdrop-blur-md px-2 py-1 rounded-xl border border-slate-800 flex items-center space-x-1 text-xs shadow-xl">
            <Sun className="w-3.5 h-3.5 text-amber-400 ml-1" />
            <select
              aria-label="Lighting preset"
              value={lightingPreset}
              onChange={(e) => setLightingPreset(e.target.value as any)}
              className="bg-transparent text-slate-300 text-xs focus:outline-none cursor-pointer pr-1"
              title="Select lighting preset"
            >
              <option value="studio" className="bg-slate-900">Studio Clean</option>
              <option value="night" className="bg-slate-900">Catacomb Violet</option>
              <option value="retro" className="bg-slate-900">Torchlight Amber</option>
            </select>
          </div>

          {/* Export GLB Action */}
          {currentGlbUrl ? (
            <a
              href={currentGlbUrl}
              download={`${activeProject?.name || 'retroforge'}_${activeSceneMode === 'learned_depth' ? 'scene_learned_depth' : activeSceneMode === 'ai_enhanced' ? 'scene_ai_enhanced' : 'scene'}.glb`}
              className="flex items-center space-x-1.5 bg-sky-600 hover:bg-sky-500 text-white px-3.5 py-1.5 rounded-xl text-xs font-semibold shadow-lg shadow-sky-600/20 transition-all active:scale-[0.98]"
              title="Download verified binary GLB level scene"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Export {activeSceneMode === 'learned_depth' ? 'Depth GLB' : activeSceneMode === 'ai_enhanced' ? 'AI GLB' : 'GLB'}</span>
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
        title="Left Click + Drag: Orbit Camera • Right Click + Drag: Pan • Scroll: Zoom"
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

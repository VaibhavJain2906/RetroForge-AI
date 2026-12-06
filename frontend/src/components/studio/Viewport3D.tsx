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
  RefreshCw,
  Maximize2,
  Lock,
  Unlock,
  MoreHorizontal,
  Play,
} from 'lucide-react';
import { Button } from '../common/Button';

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
    previewPropVariant,
    showDemoRig,
    setShowDemoRig,
    runBaselineGeneration,
  } = useStudio();
  const mountRef = useRef<HTMLDivElement | null>(null);
  const [compactMenuOpen, setCompactMenuOpen] = useState<boolean>(false);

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

  // Camera Presets handler (uses bounding box, aspect ratio, vertical & horizontal FOV)
  const applyCameraPreset = useCallback((preset: 'iso' | 'top' | 'front' | 'side' | 'fit') => {
    if (!threeRef.current) return;
    const { camera, controls } = threeRef.current;
    const { worldCenter, size } = modelFramingRef.current;

    controls.target.copy(worldCenter);

    const vFov = THREE.MathUtils.degToRad(camera.fov);
    const aspect = Math.max(camera.aspect || 1, 0.3);
    const hFov = 2 * Math.atan(Math.tan(vFov / 2) * aspect);
    const radius = Math.max(size.length() * 0.5, 1.0);
    const minHalfFov = Math.max(Math.min(vFov, hFov) * 0.5, 0.15);
    const dist = (radius / Math.sin(minHalfFov)) * 1.12;

    if (preset === 'iso' || preset === 'fit') {
      const unit = 1 / Math.sqrt(3);
      camera.position.set(worldCenter.x + dist * unit, worldCenter.y + dist * unit * 0.9, worldCenter.z + dist * unit);
    } else if (preset === 'top') {
      camera.position.set(worldCenter.x, worldCenter.y + dist, worldCenter.z + 0.001);
    } else if (preset === 'front') {
      camera.position.set(worldCenter.x, worldCenter.y + size.y * 0.2, worldCenter.z + dist);
    } else if (preset === 'side') {
      camera.position.set(worldCenter.x + dist, worldCenter.y + size.y * 0.2, worldCenter.z);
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
    scene.background = new THREE.Color(0x171918); // Atelier Slate charcoal canvas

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

    // F. Ground Grid (subdued neutral)
    const gridHelper = new THREE.GridHelper(24, 24, 0x4A504C, 0x262A28);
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

  useEffect(() => {
    initialFramingAppliedRef.current = false;
    terrainCountsRef.current = { triangles: 0, vertices: 0, blocks: 0 };
    propCountsRef.current = { triangles: 0, vertices: 0 };
    setLoadedGlbUrl(null);
    setSceneStats(null);
    if (threeRef.current) {
      while (threeRef.current.contentGroup.children.length > 0) {
        threeRef.current.contentGroup.remove(threeRef.current.contentGroup.children[0]);
      }
      while (threeRef.current.propsGroup.children.length > 0) {
        threeRef.current.propsGroup.remove(threeRef.current.propsGroup.children[0]);
      }
    }
  }, [activeProject?.id, setSceneStats]);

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
        threeRef.current.demoGroup.visible = showDemoRig;
        threeRef.current.contentGroup.visible = false;
        while (threeRef.current.contentGroup.children.length > 0) {
          threeRef.current.contentGroup.remove(threeRef.current.contentGroup.children[0]);
        }
        terrainCountsRef.current = { triangles: 0, vertices: 0, blocks: 0 };
        setLoadedGlbUrl(null);
        setSceneStats(null);
        setProvenanceLabel(
          showDemoRig ? 'Explicit Demonstration Rig (Not project geometry)' : 'Empty workspace'
        );
      }
      return;
    }

    if (loadedGlbUrl === currentGlbUrl) return;

    let cancelled = false;
    setIsLoadingGlb(true);
    setLoadError(null);

    const loader = new GLTFLoader();
    loader.load(
      currentGlbUrl,
      (gltf) => {
        if (cancelled || !threeRef.current) return;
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
              const geom = child.geometry as THREE.BufferGeometry;
              if (geom.index) {
                totalTriangles += geom.index.count / 3;
                // Orient in-memory TripoSR Marching Cubes mesh if closed signed volume is negative
                if (previewProp && geom.attributes.position) {
                  const pos = geom.attributes.position;
                  const idx = geom.index;
                  let signedVol = 0;
                  const v0 = new THREE.Vector3();
                  const v1 = new THREE.Vector3();
                  const v2 = new THREE.Vector3();
                  const cross = new THREE.Vector3();
                  for (let i = 0; i < idx.count; i += 3) {
                    v0.fromBufferAttribute(pos, idx.getX(i));
                    v1.fromBufferAttribute(pos, idx.getX(i + 1));
                    v2.fromBufferAttribute(pos, idx.getX(i + 2));
                    cross.crossVectors(v1.clone().sub(v0), v2.clone().sub(v0));
                    signedVol += v0.dot(cross);
                  }
                  if (signedVol < 0) {
                    for (let i = 0; i < idx.count; i += 3) {
                      const b = idx.getX(i + 1);
                      const c = idx.getX(i + 2);
                      idx.setX(i + 1, c);
                      idx.setX(i + 2, b);
                    }
                    idx.needsUpdate = true;
                  }
                  geom.computeVertexNormals();
                }
              } else if (geom.attributes.position) {
                totalTriangles += geom.attributes.position.count / 3;
              }
              if (geom.attributes.position) {
                totalVertices += geom.attributes.position.count;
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
            terrainVertices: 0,
            propTriangles: tris,
            propVertices: verts,
            uniquePropCount: 1,
            instantiatedPropCount: 1,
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
          const uniq = new Set(propInstances.map((i) => i.prop_id)).size;
          setSceneStats({
            triangles: tris + pTris,
            vertices: verts + pVerts,
            terrainTriangles: tris,
            terrainVertices: verts,
            propTriangles: pTris,
            propVertices: pVerts,
            uniquePropCount: uniq,
            instantiatedPropCount: propInstances.length,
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
        if (cancelled) return;
        console.error('Three.js GLTFLoader failed to load model:', err);
        setIsLoadingGlb(false);
        setLoadError('Failed to load GLB into Three.js viewport');
        setProvenanceLabel('In-Browser Demonstration Scene (GLB loading fallback)');
      }
    );
    return () => {
      cancelled = true;
    };
  }, [isModelReady, currentGlbUrl, activeSceneMode, previewPropId, applyCameraPreset, fixedCameraMode, showDemoRig]);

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
      if (inst.project_id && inst.project_id !== activeProject.id) return;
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
          if (c.isMesh && c.material && (prop.model_id || '').includes('billboard')) {
            const mats = Array.isArray(c.material) ? c.material : [c.material];
            mats.forEach((m: any) => {
              m.side = THREE.DoubleSide;
              if (m.map) m.alphaTest = Math.max(m.alphaTest || 0, 0.5);
              m.needsUpdate = true;
            });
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
          const uniq = new Set(propInstances.map((i) => i.prop_id)).size;
          setSceneStats({
            triangles: terrainCountsRef.current.triangles + pTris,
            vertices: terrainCountsRef.current.vertices + pVerts,
            terrainTriangles: terrainCountsRef.current.triangles,
            terrainVertices: terrainCountsRef.current.vertices,
            propTriangles: pTris,
            propVertices: pVerts,
            uniquePropCount: uniq,
            instantiatedPropCount: propInstances.length,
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

  const activeRepresentation = previewProp
    ? `Prop Preview (${previewProp.name})`
    : activeSceneMode === 'learned_depth' && depthStatus?.has_learned_glb
    ? 'Learned Relief'
    : activeSceneMode === 'ai_enhanced' && hasAiScene
    ? 'Enhanced Texture'
    : isModelReady
    ? 'Original'
    : showDemoRig
    ? 'Demo Geometry'
    : 'Empty';

  return (
    <div className="relative flex-1 h-full bg-[#171918] flex flex-col overflow-hidden select-none">
      {/* Compact Editor Viewport Toolbar */}
      <div className="h-10 border-b border-[#323633] bg-[#232624] px-2.5 flex items-center justify-between gap-2 z-20 flex-shrink-0">
        {/* Scene Representation */}
        <div className="flex items-center gap-1 min-w-0">
          <div className="flex items-center bg-[#171918] p-0.5 rounded border border-[#323633]" role="group" aria-label="Scene representation">
            <button
              type="button"
              onClick={() => setActiveSceneMode('baseline')}
              className={`px-2 py-1 rounded-sm text-[11px] font-medium transition-colors ${
                activeSceneMode === 'baseline'
                  ? 'bg-[#2C302D] text-[#D6A76A]'
                  : 'text-[#A8A49B] hover:text-[#E9E6DF]'
              }`}
            >
              Original
            </button>
            <button
              type="button"
              onClick={() => hasAiScene && setActiveSceneMode('ai_enhanced')}
              disabled={!hasAiScene}
              title={hasAiScene ? 'Enhanced diffusion texture' : 'Import diffusion result to enable'}
              className={`px-2 py-1 rounded-sm text-[11px] font-medium transition-colors ${
                activeSceneMode === 'ai_enhanced'
                  ? 'bg-[#2C302D] text-[#D6A76A]'
                  : hasAiScene
                  ? 'text-[#A8A49B] hover:text-[#E9E6DF]'
                  : 'text-[#5F5C55] cursor-not-allowed'
              }`}
            >
              Enhanced
            </button>
            <button
              type="button"
              onClick={() => depthStatus?.has_learned_glb && setActiveSceneMode('learned_depth')}
              disabled={!depthStatus?.has_learned_glb}
              title={depthStatus?.has_learned_glb ? 'Learned depth normal relief' : 'Import depth result to enable'}
              className={`px-2 py-1 rounded-sm text-[11px] font-medium transition-colors hidden sm:inline-flex ${
                activeSceneMode === 'learned_depth'
                  ? 'bg-[#2C302D] text-[#D6A76A]'
                  : depthStatus?.has_learned_glb
                  ? 'text-[#A8A49B] hover:text-[#E9E6DF]'
                  : 'text-[#5F5C55] cursor-not-allowed'
              }`}
            >
              Learned
            </button>
          </div>

          <div className="hidden md:block w-px h-4 bg-[#323633] mx-1" />

          {/* Display Toggles (Desktop/Tablet) */}
          <div className="hidden md:flex items-center gap-1" role="group" aria-label="Display options">
            <button
              type="button"
              onClick={() => setWireframe(!wireframe)}
              aria-pressed={wireframe}
              title="Toggle wireframe"
              className={`px-2 py-1 rounded text-[11px] flex items-center gap-1 border transition-colors ${
                wireframe
                  ? 'bg-[#D6A76A]/15 text-[#D6A76A] border-[#D6A76A]/40'
                  : 'text-[#A8A49B] hover:text-[#E9E6DF] border-transparent'
              }`}
            >
              <Box className="w-3.5 h-3.5" aria-hidden="true" />
              <span className="hidden 2xl:inline">Wire</span>
            </button>

            <button
              type="button"
              onClick={() => setShowGrid(!showGrid)}
              aria-pressed={showGrid}
              title="Toggle ground grid"
              className={`px-2 py-1 rounded text-[11px] flex items-center gap-1 border transition-colors ${
                showGrid
                  ? 'bg-[#D6A76A]/15 text-[#D6A76A] border-[#D6A76A]/40'
                  : 'text-[#A8A49B] hover:text-[#E9E6DF] border-transparent'
              }`}
            >
              <Grid3X3 className="w-3.5 h-3.5" aria-hidden="true" />
              <span className="hidden 2xl:inline">Grid</span>
            </button>

            <button
              type="button"
              onClick={() => setAutoRotate(!autoRotate)}
              aria-pressed={autoRotate}
              title={autoRotate ? 'Pause orbit rotation' : 'Resume orbit rotation'}
              className={`px-2 py-1 rounded text-[11px] flex items-center gap-1 border transition-colors ${
                autoRotate
                  ? 'bg-[#D6A76A]/15 text-[#D6A76A] border-[#D6A76A]/40'
                  : 'text-[#A8A49B] hover:text-[#E9E6DF] border-transparent'
              }`}
            >
              <Rotate3d className="w-3.5 h-3.5" aria-hidden="true" />
              <span className="hidden 2xl:inline">{autoRotate ? 'Orbiting' : 'Paused'}</span>
            </button>

            <button
              type="button"
              onClick={() => {
                const next = !fixedCameraMode;
                setFixedCameraMode(next);
                if (next) setAutoRotate(false);
              }}
              aria-pressed={fixedCameraMode}
              title="Fixed-camera comparison lock"
              className={`px-2 py-1 rounded text-[11px] flex items-center gap-1 border transition-colors ${
                fixedCameraMode
                  ? 'bg-[#D6A76A]/15 text-[#D6A76A] border-[#D6A76A]/40'
                  : 'text-[#A8A49B] hover:text-[#E9E6DF] border-transparent'
              }`}
            >
              {fixedCameraMode ? <Lock className="w-3.5 h-3.5" aria-hidden="true" /> : <Unlock className="w-3.5 h-3.5" aria-hidden="true" />}
              <span className="hidden 2xl:inline">Compare</span>
            </button>
          </div>
        </div>

        {/* Camera Presets & Lighting */}
        <div className="flex items-center gap-1 flex-shrink-0">
          <div className="hidden xl:flex items-center gap-0.5" role="group" aria-label="Camera presets">
            {(['iso', 'front', 'side', 'top'] as const).map((preset) => (
              <button
                key={preset}
                type="button"
                onClick={() => applyCameraPreset(preset)}
                className="px-1.5 py-1 text-[11px] font-mono text-[#A8A49B] hover:text-[#E9E6DF] hover:bg-[#2C302D] rounded capitalize"
                title={`${preset} camera view`}
              >
                {preset}
              </button>
            ))}
          </div>

          <button
            type="button"
            onClick={() => applyCameraPreset('fit')}
            className="px-2 py-1 text-[11px] text-[#A8A49B] hover:text-[#E9E6DF] hover:bg-[#2C302D] rounded flex items-center gap-1"
            title="Fit scene to viewport"
          >
            <Maximize2 className="w-3.5 h-3.5" aria-hidden="true" />
            <span>Fit</span>
          </button>

          <div className="hidden lg:flex items-center bg-[#171918] px-2 h-7 rounded border border-[#323633] gap-1 text-xs">
            <Sun className="w-3.5 h-3.5 text-[#D6A76A]" aria-hidden="true" />
            <select
              aria-label="Lighting preset"
              value={lightingPreset}
              onChange={(e) => setLightingPreset(e.target.value as any)}
              className="bg-transparent text-[#E9E6DF] text-[11px] focus:outline-none cursor-pointer"
            >
              <option value="studio" className="bg-[#232624]">Studio Clean</option>
              <option value="night" className="bg-[#232624]">Catacomb Violet</option>
              <option value="retro" className="bg-[#232624]">Torchlight Amber</option>
            </select>
          </div>

          {/* Overflow Menu on Compact Screens (<1280px) */}
          <div className="relative xl:hidden">
            <button
              type="button"
              aria-label="More viewport controls"
              aria-expanded={compactMenuOpen}
              onClick={() => setCompactMenuOpen(!compactMenuOpen)}
              className="p-1.5 rounded border border-[#323633] bg-[#171918] text-[#A8A49B] hover:text-[#E9E6DF]"
            >
              <MoreHorizontal className="w-4 h-4" aria-hidden="true" />
            </button>
            {compactMenuOpen && (
              <div className="absolute right-0 top-9 w-48 rounded border border-[#4A504C] bg-[#232624] shadow-xl p-2 space-y-1.5 z-30 text-xs">
                <button
                  type="button"
                  onClick={() => { setWireframe(!wireframe); setCompactMenuOpen(false); }}
                  className="w-full text-left px-2 py-1 rounded hover:bg-[#2C302D] text-[#E9E6DF]"
                >
                  Wireframe: {wireframe ? 'On' : 'Off'}
                </button>
                <button
                  type="button"
                  onClick={() => { setShowGrid(!showGrid); setCompactMenuOpen(false); }}
                  className="w-full text-left px-2 py-1 rounded hover:bg-[#2C302D] text-[#E9E6DF]"
                >
                  Grid: {showGrid ? 'On' : 'Off'}
                </button>
                <button
                  type="button"
                  onClick={() => { setAutoRotate(!autoRotate); setCompactMenuOpen(false); }}
                  className="w-full text-left px-2 py-1 rounded hover:bg-[#2C302D] text-[#E9E6DF]"
                >
                  Orbit: {autoRotate ? 'Active' : 'Paused'}
                </button>
                <button
                  type="button"
                  onClick={() => { applyCameraPreset('iso'); setCompactMenuOpen(false); }}
                  className="w-full text-left px-2 py-1 rounded hover:bg-[#2C302D] text-[#E9E6DF]"
                >
                  Camera: Isometric
                </button>
                <button
                  type="button"
                  onClick={() => { applyCameraPreset('top'); setCompactMenuOpen(false); }}
                  className="w-full text-left px-2 py-1 rounded hover:bg-[#2C302D] text-[#E9E6DF]"
                >
                  Camera: Top
                </button>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Main 3D WebGL Canvas Mount */}
      <div
        ref={mountRef}
        className="w-full flex-1 min-h-0 relative cursor-grab active:cursor-grabbing"
        title="Left-click + drag: Orbit • Right-click + drag: Pan • Scroll: Zoom"
      />

      {/* Intentional Empty State when no real scene exists */}
      {!isModelReady && !isGenerating && !isLoadingGlb && !showDemoRig && (
        <div className="absolute inset-x-0 top-10 bottom-7 flex items-center justify-center p-4 pointer-events-none z-10">
          <div className="pointer-events-auto max-w-sm w-full rounded border border-[#323633] bg-[#232624]/95 p-5 text-center space-y-3">
            <h3 className="text-[15px] font-semibold text-[#E9E6DF]">No terrain generated yet</h3>
            <p className="text-xs text-[#A8A49B] leading-relaxed">
              {activeProject
                ? `Generate procedural 3D terrain for "${activeProject.name}" from its tileset and map.`
                : 'Select or create a project to generate 3D terrain.'}
            </p>
            <div className="flex flex-wrap items-center justify-center gap-2 pt-1">
              {activeProject && (
                <Button
                  variant="primary"
                  size="sm"
                  onClick={() => runBaselineGeneration({ extrusionScale: 1.2, reliefStrength: 1.0, generateNormals: true, greedyMeshing: true })}
                  icon={<Play className="w-3.5 h-3.5 fill-current" />}
                >
                  Generate terrain
                </Button>
              )}
              <Button variant="secondary" size="sm" onClick={() => setShowDemoRig(true)}>
                Preview demo geometry
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Generation Overlay */}
      {isGenerating && (
        <div className="absolute inset-0 bg-[#171918]/80 flex flex-col items-center justify-center space-y-2 z-30">
          <RefreshCw className="w-8 h-8 text-[#D6A76A] animate-spin" aria-hidden="true" />
          <div className="text-sm font-semibold text-[#E9E6DF]">Generating terrain...</div>
          <div className="text-xs text-[#A8A49B] font-mono">
            Stage: {currentJob?.stage || 'building_textured_glb'}
          </div>
        </div>
      )}

      {/* Loading GLB Overlay */}
      {isLoadingGlb && (
        <div className="absolute inset-0 bg-[#171918]/70 flex flex-col items-center justify-center space-y-2 z-25">
          <RefreshCw className="w-6 h-6 text-[#789580] animate-spin" aria-hidden="true" />
          <p className="text-xs font-medium text-[#E9E6DF]">Loading scene GLB...</p>
        </div>
      )}

      {loadError && (
        <div className="absolute top-12 left-3 right-3 z-25 p-2 rounded border border-[#E07A70]/60 bg-[#232624] text-xs text-[#E07A70]">
          {loadError}
        </div>
      )}

      {/* Compact Viewport Status & Provenance Strip */}
      <div className="h-7 border-t border-[#323633] bg-[#232624]/95 px-3 flex items-center justify-between gap-3 text-[11px] font-mono text-[#A8A49B] flex-shrink-0">
        <div className="flex items-center gap-2 min-w-0">
          <span className="text-[#E9E6DF] truncate">{activeRepresentation}</span>
          <span className="text-[#848078] hidden sm:inline">·</span>
          <span className="truncate hidden sm:inline">{provenanceLabel}</span>
        </div>
        <div className="flex items-center gap-2 flex-shrink-0">
          {loadedGlbUrl && sceneStats ? (
            <span className="text-[#E9E6DF]">
              {sceneStats.triangles.toLocaleString()} tris
              {previewProp ? ` · ${previewPropVariant}` : ''}
            </span>
          ) : (
            <span>{showDemoRig ? 'Demo geometry' : 'No mesh loaded'}</span>
          )}
        </div>
      </div>
    </div>
  );
};

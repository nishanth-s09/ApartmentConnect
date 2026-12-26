import { useEffect, useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";
import type { PublicBlockDTO } from "../../api/types";

const TREE_COORDS: [number, number, number][] = [
  [-15.5, 0, -6.5],
  [-14.8, 0, 1.5],
  [-14.0, 0, 6.2],
  [-5.2, 0, -6.8],
  [-4.6, 0, 6.2],
  [4.8, 0, -6.6],
  [4.8, 0, 6.0],
  [14.5, 0, -6.2],
  [15.2, 0, 1.2],
  [14.0, 0, 6.4],
  [-1.2, 0, -5.8],
  [1.4, 0, -5.6],
  [-10.2, 0, 5.2],
  [10.2, 0, 5.2],
];

const LAMP_COORDS: [number, number, number][] = [
  [-6.2, 0, 4.2],
  [-2.2, 0, 4.4],
  [2.2, 0, 4.4],
  [6.2, 0, 4.2],
  [-11.8, 0, 3.8],
  [11.8, 0, 3.8],
  [-5.5, 0, -3.5],
  [5.5, 0, -3.5],
];

export function TreesInstanced({ animate, lowDetail }: { animate: boolean; lowDetail: boolean }) {
  const trunksRef = useRef<THREE.InstancedMesh>(null);
  const canopiesRef = useRef<THREE.InstancedMesh>(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  const coords = useMemo(
    () => (lowDetail ? TREE_COORDS.filter((_, i) => i % 2 === 0) : TREE_COORDS),
    [lowDetail]
  );

  useEffect(() => {
    if (!trunksRef.current || !canopiesRef.current) return;
    const canopyColors = [
      new THREE.Color("#8DA991"),
      new THREE.Color("#A9BDAA"),
      new THREE.Color("#7B977E"),
    ];
    coords.forEach(([x, y, z], i) => {
      const scale = 0.85 + ((i * 17) % 5) * 0.1;
      dummy.position.set(x, y + 0.65 * scale, z);
      dummy.rotation.set(0, i * 0.9, 0);
      dummy.scale.set(scale, scale, scale);
      dummy.updateMatrix();
      trunksRef.current!.setMatrixAt(i, dummy.matrix);

      dummy.position.set(x, y + 1.9 * scale, z);
      dummy.rotation.set(0, i * 0.7, 0);
      dummy.scale.set(scale, scale * 1.15, scale);
      dummy.updateMatrix();
      canopiesRef.current!.setMatrixAt(i, dummy.matrix);
      canopiesRef.current!.setColorAt(i, canopyColors[i % canopyColors.length]);
    });
    trunksRef.current.instanceMatrix.needsUpdate = true;
    canopiesRef.current.instanceMatrix.needsUpdate = true;
    if (canopiesRef.current.instanceColor) canopiesRef.current.instanceColor.needsUpdate = true;
  }, [coords, dummy]);

  useFrame(({ clock }) => {
    if (!animate || !canopiesRef.current) return;
    const t = clock.getElapsedTime();
    coords.forEach(([x, y, z], i) => {
      const scale = 0.85 + ((i * 17) % 5) * 0.1;
      const sway = Math.sin(t * 1.15 + i * 0.8) * 0.045;
      dummy.position.set(x + sway * 1.4, y + 1.9 * scale, z);
      dummy.rotation.set(sway * 0.6, i * 0.7, -sway);
      dummy.scale.set(scale, scale * 1.15, scale);
      dummy.updateMatrix();
      canopiesRef.current!.setMatrixAt(i, dummy.matrix);
    });
    canopiesRef.current.instanceMatrix.needsUpdate = true;
  });

  return (
    <group>
      <instancedMesh ref={trunksRef} args={[undefined, undefined, coords.length]} castShadow receiveShadow>
        <cylinderGeometry args={[0.14, 0.22, 1.3, 6]} />
        <meshStandardMaterial color="#6F5D4F" roughness={0.92} />
      </instancedMesh>
      <instancedMesh ref={canopiesRef} args={[undefined, undefined, coords.length]} castShadow>
        <dodecahedronGeometry args={[1.05, 0]} />
        <meshStandardMaterial roughness={0.86} />
      </instancedMesh>
    </group>
  );
}

export function PathLampsInstanced() {
  const postsRef = useRef<THREE.InstancedMesh>(null);
  const bulbsRef = useRef<THREE.InstancedMesh>(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);

  useEffect(() => {
    if (!postsRef.current || !bulbsRef.current) return;
    LAMP_COORDS.forEach(([x, y, z], i) => {
      dummy.position.set(x, y + 0.55, z);
      dummy.scale.set(1, 1, 1);
      dummy.updateMatrix();
      postsRef.current!.setMatrixAt(i, dummy.matrix);

      dummy.position.set(x, y + 1.15, z);
      dummy.updateMatrix();
      bulbsRef.current!.setMatrixAt(i, dummy.matrix);
    });
    postsRef.current.instanceMatrix.needsUpdate = true;
    bulbsRef.current.instanceMatrix.needsUpdate = true;
  }, [dummy]);

  return (
    <group>
      <instancedMesh ref={postsRef} args={[undefined, undefined, LAMP_COORDS.length]} castShadow>
        <cylinderGeometry args={[0.055, 0.065, 1.1, 6]} />
        <meshStandardMaterial color="#183B38" roughness={0.55} />
      </instancedMesh>
      <instancedMesh ref={bulbsRef} args={[undefined, undefined, LAMP_COORDS.length]}>
        <sphereGeometry args={[0.11, 8, 8]} />
        <meshStandardMaterial color="#FFF3D2" emissive="#F5DFAB" emissiveIntensity={0.65} roughness={0.25} />
      </instancedMesh>
    </group>
  );
}

export function WindowsInstanced({ blocks }: { blocks: PublicBlockDTO[] }) {
  const meshRef = useRef<THREE.InstancedMesh>(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);

  const matrices = useMemo(() => {
    const out: THREE.Matrix4[] = [];
    const m = new THREE.Matrix4();
    const q = new THREE.Quaternion();
    const s = new THREE.Vector3(1, 1, 1);
    const blockRot = new THREE.Quaternion();
    const localPos = new THREE.Vector3();
    const blockOrigin = new THREE.Vector3();

    blocks.forEach((b) => {
      const floors = Math.max(1, Math.min(b.floor_count, 10));
      const cols = Math.max(2, Math.min(b.flats_per_floor, 6));
      const width = 5.4;
      const depth = 3.8;
      const floorH = 1.38;
      blockOrigin.set(b.position[0], b.position[1], b.position[2]);
      blockRot.setFromAxisAngle(new THREE.Vector3(0, 1, 0), b.rotation_y || 0);

      for (let f = 0; f < floors; f++) {
        const wy = 1.05 + f * floorH;
        // Front & back faces
        for (let c = 0; c < cols; c++) {
          const wx = -width / 2 + 0.72 + c * ((width - 1.44) / Math.max(cols - 1, 1));
          // Front
          localPos.set(wx, wy, depth / 2 + 0.03).applyQuaternion(blockRot).add(blockOrigin);
          q.copy(blockRot);
          m.compose(localPos, q, s);
          out.push(m.clone());
          // Back
          localPos.set(wx, wy, -depth / 2 - 0.03).applyQuaternion(blockRot).add(blockOrigin);
          m.compose(localPos, q, s);
          out.push(m.clone());
        }
      }
    });
    return out;
  }, [blocks]);

  useEffect(() => {
    if (!meshRef.current) return;
    matrices.forEach((mat, i) => meshRef.current!.setMatrixAt(i, mat));
    meshRef.current.instanceMatrix.needsUpdate = true;
    dummy.updateMatrix();
  }, [matrices, dummy]);

  if (matrices.length === 0) return null;

  return (
    <instancedMesh ref={meshRef} args={[undefined, undefined, matrices.length]}>
      <boxGeometry args={[0.72, 0.72, 0.08]} />
      <meshStandardMaterial color="#183B38" metalness={0.22} roughness={0.32} />
    </instancedMesh>
  );
}

export function BuildingBlock({
  block,
  selected,
  onSelect,
}: {
  block: PublicBlockDTO;
  selected: boolean;
  onSelect: (b: PublicBlockDTO) => void;
}) {
  const floors = Math.max(1, Math.min(block.floor_count, 10));
  const floorH = 1.38;
  const totalH = floors * floorH + 0.45;
  const width = 5.4;
  const depth = 3.8;

  return (
    <group
      position={block.position}
      rotation={[0, block.rotation_y || 0, 0]}
      onClick={(e) => {
        e.stopPropagation();
        onSelect(block);
      }}
      onPointerOver={() => {
        document.body.style.cursor = "pointer";
      }}
      onPointerOut={() => {
        document.body.style.cursor = "auto";
      }}
    >
      {/* Plinth */}
      <mesh position={[0, 0.16, 0]} receiveShadow castShadow>
        <boxGeometry args={[width + 0.5, 0.32, depth + 0.5]} />
        <meshStandardMaterial color="#D6DBD3" roughness={0.9} />
      </mesh>
      {/* Main architectural mass */}
      <mesh position={[0, 0.3 + totalH / 2, 0]} castShadow receiveShadow>
        <boxGeometry args={[width, totalH, depth]} />
        <meshStandardMaterial
          color={selected ? "#FAFBF7" : block.color_tint || "#F7F7F2"}
          roughness={0.86}
        />
      </mesh>
      {/* Balcony horizontal bands */}
      {Array.from({ length: floors }).map((_, idx) => (
        <mesh key={idx} position={[0, 0.55 + idx * floorH, 0]} castShadow receiveShadow>
          <boxGeometry args={[width + 0.18, 0.11, depth + 0.18]} />
          <meshStandardMaterial color={selected ? "#A9BDAA" : "#E3E6DE"} roughness={0.88} />
        </mesh>
      ))}
      {/* Deep Teal cornice / roof rim */}
      <mesh position={[0, 0.35 + totalH, 0]} castShadow receiveShadow>
        <boxGeometry args={[width + 0.28, 0.24, depth + 0.28]} />
        <meshStandardMaterial
          color={selected ? "#1F5C3A" : "#183B38"}
          roughness={0.62}
        />
      </mesh>
      {/* Rooftop utility/water tank housing */}
      <mesh position={[1.4, 0.72 + totalH, -0.7]} castShadow>
        <boxGeometry args={[1.2, 0.58, 1.0]} />
        <meshStandardMaterial color="#E8EAE5" roughness={0.85} />
      </mesh>
      <mesh position={[-1.2, 0.58 + totalH, 0.4]} castShadow>
        <boxGeometry args={[1.5, 0.14, 1.0]} />
        <meshStandardMaterial color="#2C4F4C" roughness={0.5} />
      </mesh>
    </group>
  );
}

export function GroundsAndCampus() {
  return (
    <group>
      {/* Outer warm lawn plinth */}
      <mesh position={[0, -0.25, 0]} receiveShadow>
        <boxGeometry args={[38, 0.5, 22]} />
        <meshStandardMaterial color="#E3E6DF" roughness={0.95} />
      </mesh>
      {/* Soft sage garden turf */}
      <mesh position={[0, 0.01, 0]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <planeGeometry args={[35, 19.5]} />
        <meshStandardMaterial color="#B6C6B5" roughness={0.96} />
      </mesh>
      {/* Internal ring road */}
      <mesh position={[0, 0.025, 5.2]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <planeGeometry args={[33, 2.3]} />
        <meshStandardMaterial color="#CFD4CE" roughness={0.92} />
      </mesh>
      {/* Pedestrian courtyard walkway */}
      <mesh position={[0, 0.03, 0.2]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <planeGeometry args={[26, 1.4]} />
        <meshStandardMaterial color="#F2F3ED" roughness={0.9} />
      </mesh>
      {/* Subtle Parking bays (visual architectural detail) */}
      <group position={[0, 0.035, 7.6]}>
        <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
          <planeGeometry args={[16, 2.1]} />
          <meshStandardMaterial color="#C6CCC6" roughness={0.93} />
        </mesh>
        {Array.from({ length: 8 }).map((_, idx) => (
          <mesh key={idx} position={[-7 + idx * 2, 0.01, 0]} rotation={[-Math.PI / 2, 0, 0]}>
            <planeGeometry args={[0.08, 1.9]} />
            <meshStandardMaterial color="#F7F7F2" roughness={0.9} />
          </mesh>
        ))}
      </group>
      {/* Clubhouse Pavilion (rear courtyard center) */}
      <group position={[0, 0, -5.8]}>
        <mesh position={[0, 0.55, 0]} castShadow receiveShadow>
          <boxGeometry args={[4.8, 1.1, 2.4]} />
          <meshStandardMaterial color="#F7F7F2" roughness={0.85} />
        </mesh>
        <mesh position={[0, 1.2, 0]} castShadow>
          <boxGeometry args={[5.4, 0.18, 3.0]} />
          <meshStandardMaterial color="#183B38" roughness={0.6} />
        </mesh>
      </group>
      {/* Badminton Court subtle sage/teal court marking */}
      <mesh position={[-9.5, 0.035, -6.2]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <planeGeometry args={[4.2, 2.6]} />
        <meshStandardMaterial color="#7F9B8E" roughness={0.9} />
      </mesh>
    </group>
  );
}

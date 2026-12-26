import { useEffect, useRef, useState } from "react";
import { Canvas, useThree } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei";
import gsap from "gsap";
import { Building2, Layers, Pause, Play, X } from "lucide-react";
import type { PublicBlockDTO, PublicCampusDTO } from "../../api/types";
import { useMediaQuery, usePageVisible, useReducedMotion } from "../../hooks/useEnvironment";
import { ArchitecturalCampusSvg } from "../../components/feedback/ArchitecturalCampusSvg";
import { isWebGLAvailable, WebGLGuard } from "../core/WebGLGuard";
import {
  BuildingBlock,
  GroundsAndCampus,
  PathLampsInstanced,
  TreesInstanced,
  WindowsInstanced,
} from "../procedural/CampusAssets";

const DEFAULT_BLOCKS: PublicBlockDTO[] = [
  { id: "a", code: "A", name: "Block A — Banyan Wing", floor_count: 4, flats_per_floor: 4, total_flats: 16, position: [-9.2, 0, -1.6], rotation_y: 0.08, color_tint: "#F7F7F2" },
  { id: "b", code: "B", name: "Block B — Gulmohar Wing", floor_count: 4, flats_per_floor: 4, total_flats: 16, position: [0, 0, 1.2], rotation_y: 0, color_tint: "#F2F3EC" },
  { id: "c", code: "C", name: "Block C — Neem Wing", floor_count: 4, flats_per_floor: 4, total_flats: 16, position: [9.2, 0, -1.6], rotation_y: -0.08, color_tint: "#EFEFE8" },
];

function CameraRig({
  selectedBlock,
  reducedMotion,
}: {
  selectedBlock: PublicBlockDTO | null;
  reducedMotion: boolean;
}) {
  const { camera } = useThree();

  useEffect(() => {
    const targetPos = selectedBlock
      ? {
          x: selectedBlock.position[0] * 0.72 + 4.5,
          y: 7.2,
          z: selectedBlock.position[2] + 13.5,
        }
      : { x: 14.5, y: 11.2, z: 22.5 };

    if (reducedMotion) {
      camera.position.set(targetPos.x, targetPos.y, targetPos.z);
      camera.lookAt(selectedBlock ? selectedBlock.position[0] : 0, 1.8, 0);
      return;
    }

    const ctx = gsap.context(() => {
      gsap.to(camera.position, {
        x: targetPos.x,
        y: targetPos.y,
        z: targetPos.z,
        duration: 1.05,
        ease: "power2.out",
      });
    });
    return () => ctx.revert();
  }, [camera, selectedBlock, reducedMotion]);

  return null;
}

export default function PublicCampusScene({ campus }: { campus?: PublicCampusDTO }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [inView, setInView] = useState(true);
  const [paused, setPaused] = useState(false);
  const [contextLost, setContextLost] = useState(false);
  const [selectedBlock, setSelectedBlock] = useState<PublicBlockDTO | null>(null);
  const [webglOk] = useState(() => isWebGLAvailable());

  const reducedMotion = useReducedMotion();
  const pageVisible = usePageVisible();
  const isCompact = useMediaQuery("(max-width: 767px)");

  const blocks = campus?.blocks?.length ? campus.blocks : DEFAULT_BLOCKS;
  const shouldAnimate = inView && pageVisible && !paused && !reducedMotion;

  useEffect(() => {
    if (!containerRef.current) return;
    const obs = new IntersectionObserver(
      ([entry]) => setInView(entry.isIntersecting),
      { threshold: 0.08 }
    );
    obs.observe(containerRef.current);
    return () => obs.disconnect();
  }, []);

  if (!webglOk || contextLost) {
    return (
      <div className="relative w-full h-full overflow-hidden rounded-card bg-warm-ivory">
        <ArchitecturalCampusSvg className="w-full h-full object-cover" />
        <div className="absolute bottom-3 left-3 glass-3d-card rounded-full px-3 py-1 text-sm text-deep-teal">
          Static architectural view
        </div>
      </div>
    );
  }

  return (
    <div ref={containerRef} className="relative w-full h-full overflow-hidden rounded-card bg-[#EBF0EE]">
      <WebGLGuard>
        <Canvas
          shadows={!isCompact}
          dpr={isCompact ? [1, 1.25] : [1, 1.75]}
          camera={{ position: [14.5, 11.2, 22.5], fov: 36, near: 0.5, far: 120 }}
          frameloop={shouldAnimate || selectedBlock ? "always" : "demand"}
          onCreated={({ gl }) => {
            const canvas = gl.domElement;
            const handleLost = (e: Event) => {
              e.preventDefault();
              setContextLost(true);
            };
            canvas.addEventListener("webglcontextlost", handleLost);
          }}
        >
          <color attach="background" args={["#EEF2EE"]} />
          <fog attach="fog" args={["#EEF2EE", 34, 72]} />

          <hemisphereLight args={["#DCE6E5", "#A9BDAA", 0.92]} />
          <directionalLight
            position={[16, 22, 12]}
            intensity={1.15}
            color="#FFF4E0"
            castShadow={!isCompact}
            shadow-mapSize-width={isCompact ? 1024 : 2048}
            shadow-mapSize-height={isCompact ? 1024 : 2048}
            shadow-camera-left={-22}
            shadow-camera-right={22}
            shadow-camera-top={16}
            shadow-camera-bottom={-16}
          />

          <GroundsAndCampus />
          {blocks.map((b) => (
            <BuildingBlock
              key={b.id}
              block={b}
              selected={selectedBlock?.id === b.id}
              onSelect={(blk) => setSelectedBlock(blk)}
            />
          ))}
          <WindowsInstanced blocks={blocks} />
          <TreesInstanced animate={shouldAnimate} lowDetail={isCompact} />
          <PathLampsInstanced />

          <CameraRig selectedBlock={selectedBlock} reducedMotion={reducedMotion} />
          <OrbitControls
            makeDefault
            enablePan={false}
            enableDamping
            dampingFactor={0.05}
            autoRotate={shouldAnimate && !selectedBlock}
            autoRotateSpeed={0.42}
            minDistance={12}
            maxDistance={36}
            minPolarAngle={Math.PI / 6}
            maxPolarAngle={Math.PI / 2.25}
          />
        </Canvas>
      </WebGLGuard>

      {/* Motion toggle + interaction hint */}
      <div className="absolute bottom-3 left-3 right-3 flex items-center justify-between gap-2 pointer-events-none">
        <span className="glass-3d-card rounded-full px-3 py-1.5 text-sm text-deep-teal pointer-events-auto">
          Click a block to explore · Drag to orbit
        </span>
        {!reducedMotion && (
          <button
            type="button"
            onClick={() => setPaused((p) => !p)}
            aria-pressed={paused}
            aria-label={paused ? "Resume 3D motion" : "Pause 3D motion"}
            className="glass-3d-card rounded-full px-3.5 py-1.5 text-sm font-medium text-deep-teal inline-flex items-center gap-1.5 hover:bg-warm-ivory pointer-events-auto focus:outline-none focus-visible:ring-2 focus-visible:ring-deep-teal"
          >
            {paused ? <Play className="h-3.5 w-3.5" aria-hidden="true" /> : <Pause className="h-3.5 w-3.5" aria-hidden="true" />}
            <span>{paused ? "Resume" : "Pause"}</span>
          </button>
        )}
      </div>

      {/* Public-only block info card (ZERO PII) */}
      {selectedBlock && (
        <div
          className="absolute top-3 right-3 w-[260px] glass-3d-card rounded-card p-4 text-charcoal space-y-2.5"
          role="dialog"
          aria-label={`Public details for ${selectedBlock.name}`}
        >
          <div className="flex items-start justify-between gap-2">
            <div>
              <p className="text-sm font-medium text-muted">Public Overview</p>
              <h3 className="font-display font-bold text-deep-teal text-lg leading-tight">
                {selectedBlock.name}
              </h3>
            </div>
            <button
              type="button"
              onClick={() => setSelectedBlock(null)}
              aria-label="Close block details"
              className="p-1 rounded-full hover:bg-soft-grey text-deep-teal"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
          <div className="grid grid-cols-2 gap-2 pt-1 text-sm">
            <div className="rounded-control bg-white/75 p-2 border border-soft-grey">
              <div className="flex items-center gap-1 text-muted">
                <Layers className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Floors</span>
              </div>
              <p className="font-semibold text-deep-teal tabular-nums mt-0.5">{selectedBlock.floor_count}</p>
            </div>
            <div className="rounded-control bg-white/75 p-2 border border-soft-grey">
              <div className="flex items-center gap-1 text-muted">
                <Building2 className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Flats</span>
              </div>
              <p className="font-semibold text-deep-teal tabular-nums mt-0.5">{selectedBlock.total_flats}</p>
            </div>
          </div>
          {campus?.facilities && campus.facilities.length > 0 && (
            <p className="text-sm text-muted">
              Shared access: {campus.facilities.join(", ")}.
            </p>
          )}
          <p className="text-xs text-muted">No resident or private data is shown publicly.</p>
        </div>
      )}
    </div>
  );
}

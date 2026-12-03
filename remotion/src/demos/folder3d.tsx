// 3D test: a folder opens and a document flies into it. 1080x1920, 3 s.
// Own entry point, so Root.tsx stays untouched:
//   npx remotion render src/demos/folder3d.tsx folder3d <out.mp4> --gl=angle
// All motion comes from useCurrentFrame(). Never useFrame() from React Three Fiber.
import { ThreeCanvas } from "@remotion/three";
import React, { useMemo } from "react";
import {
  AbsoluteFill,
  Composition,
  Easing,
  interpolate,
  registerRoot,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { CatmullRomCurve3, DoubleSide, Shape, Vector3 } from "three";
import { brand, darken, lighten, mix, rgba } from "../brand";

const W = 4.2; // folder width
const H = 3.0; // folder height
const DEPTH = 0.1;

// Flight path: in from lower left, across the bottom, up the right side, over the top, above the folder.
const FLIGHT = new CatmullRomCurve3(
  [
    new Vector3(-4.6, -2.4, 1.5),
    new Vector3(-1.2, -2.5, 2.2),
    new Vector3(1.4, -0.9, 3.1),
    new Vector3(1.35, 2.2, 2.7),
    new Vector3(-1.2, 3.3, 0.8),
    new Vector3(-0.8, 3.45, 0.2),
    new Vector3(0, 3.3, 0),
  ],
);
const TAKEOFF = 12;
const ARRIVE = 62;

const roundedShape = (w: number, h: number, r: number, tab = 0) => {
  const x = -w / 2;
  const s = new Shape();
  s.moveTo(x + r, 0);
  s.lineTo(x + w - r, 0);
  s.quadraticCurveTo(x + w, 0, x + w, r);
  s.lineTo(x + w, h - r);
  s.quadraticCurveTo(x + w, h, x + w - r, h);
  if (tab > 0) {
    s.lineTo(x + w * 0.46, h);
    s.lineTo(x + w * 0.38, h + tab);
  }
  s.lineTo(x + r, h + tab);
  s.quadraticCurveTo(x, h + tab, x, h + tab - r);
  s.lineTo(x, r);
  s.quadraticCurveTo(x, 0, x + r, 0);
  return s;
};

/** Extruded panel whose origin is the middle of its bottom edge (the hinge). */
const Panel: React.FC<{ w: number; h: number; color: string; tab?: number }> = ({ w, h, color, tab }) => {
  const shape = useMemo(() => roundedShape(w, h, 0.18, tab), [w, h, tab]);
  return (
    <mesh>
      <extrudeGeometry
        args={[shape, { depth: DEPTH, bevelEnabled: true, bevelSize: 0.03, bevelThickness: 0.03, bevelSegments: 3 }]}
      />
      <meshStandardMaterial color={color} roughness={0.45} metalness={0.15} />
    </mesh>
  );
};

const LINES = [0.82, 0.95, 0.7, 0.9, 0.6, 0.85];

const Sheet: React.FC = () => (
  <group>
    <mesh>
      <boxGeometry args={[2.7, 3.4, 0.05]} />
      <meshStandardMaterial color={brand.text} roughness={0.8} side={DoubleSide} />
    </mesh>
    <mesh position={[-0.45, 1.25, 0.035]}>
      <boxGeometry args={[1.4, 0.24, 0.02]} />
      <meshStandardMaterial color={brand.accent} />
    </mesh>
    {LINES.map((len, i) => (
      <mesh key={i} position={[-1.15 + (2.3 * len) / 2, 0.7 - i * 0.34, 0.035]}>
        <boxGeometry args={[2.3 * len, 0.1, 0.02]} />
        <meshStandardMaterial color={mix(brand.text, brand.background, 0.45)} />
      </mesh>
    ))}
  </group>
);

const Scene: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

  const enter = spring({ frame, fps, config: { damping: 14, stiffness: 120 } });
  const open = spring({ frame: frame - 10, fps, config: { damping: 13, stiffness: 90 } });
  // Flight: 1) loop across the frame to a point above the folder, 2) drop into it.
  const fly = interpolate(frame, [TAKEOFF, ARRIVE], [0, 1], { ...clamp, easing: Easing.bezier(0.35, 0.15, 0.35, 1) });
  const drop = spring({ frame: frame - ARRIVE, fps, config: { damping: 16, stiffness: 150 } });
  const close = spring({ frame: frame - 74, fps, config: { damping: 12, stiffness: 140 } });
  // Small impact bounce when the document lands.
  const hit = interpolate(frame, [68, 72, 80], [0, 1, 0], clamp);

  const coverAngle = open * 0.62 - close * 0.4;
  const point = FLIGHT.getPoint(fly);
  const docY = point.y - drop * 3.05;
  // One full cartwheel in the picture plane, so the printed face stays visible; ends flat.
  const docRotation: [number, number, number] = [
    Math.sin(fly * Math.PI * 2) * 0.35,
    Math.sin(fly * Math.PI * 3) * 0.7 * (1 - fly),
    (1 - fly) * Math.PI * 2,
  ];
  const docScale = interpolate(fly, [0, 0.8, 1], [0.62, 0.7, 1]);

  return (
    <>
      <ambientLight intensity={1.1} />
      <directionalLight position={[4, 6, 8]} intensity={2} />
      <pointLight position={[-4, -1, 4]} color={brand.accent} intensity={40} />
      <pointLight position={[3, 3, -3]} color={brand.highlight} intensity={30} />

      <group
        position={[0, -0.5 - hit * 0.18, 0]}
        rotation={[-0.12, interpolate(frame, [0, 90], [-0.38, 0.16]), 0]}
        scale={enter}
      >
        <group position={[0, -H / 2, -0.28]}>
          <Panel w={W} h={H} tab={0.38} color={darken(brand.accent, 0.35)} />
        </group>

        <group position={[point.x, docY, point.z - 0.04]} rotation={docRotation} scale={docScale}>
          {frame >= TAKEOFF ? <Sheet /> : null}
        </group>

        <group position={[0, -H / 2, 0.14]} rotation={[coverAngle, 0, 0]}>
          <Panel w={W} h={H * 0.84} color={brand.accent} />
          <mesh position={[0, H * 0.42, DEPTH + 0.05]}>
            <boxGeometry args={[1.5, 0.42, 0.03]} />
            <meshStandardMaterial color={lighten(brand.accent, 0.55)} />
          </mesh>
        </group>
      </group>
    </>
  );
};

const Folder3D: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const landed = interpolate(frame, [68, 74, 90], [0, 1, 0.45], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill style={{ backgroundColor: brand.background }}>
      <AbsoluteFill
        style={{
          background: `radial-gradient(circle at 50% 55%, ${rgba(brand.accent, 0.22 + landed * 0.3)}, transparent 55%)`,
        }}
      />
      <AbsoluteFill
        style={{
          backgroundImage: `radial-gradient(${rgba(brand.text, 0.14)} 2px, transparent 2px)`,
          backgroundSize: "60px 60px",
          backgroundPosition: `0 ${-frame}px`,
        }}
      />
      <ThreeCanvas width={width} height={height} camera={{ fov: 35, position: [0, 1.4, 15] }}>
        <Scene />
      </ThreeCanvas>
    </AbsoluteFill>
  );
};

registerRoot(() => (
  <Composition id="folder3d" component={Folder3D} durationInFrames={90} fps={30} width={1080} height={1920} />
));

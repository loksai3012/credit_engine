import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import type { Decision } from "../shared/api";

export function RiskScene({ decisions }: { decisions: Decision[] }) {
  const host = useRef<HTMLDivElement>(null);
  const [supported, setSupported] = useState(true);

  useEffect(() => {
    const element = host.current;
    if (!element || !decisions.length) return;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch {
      setSupported(false);
      return;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
    renderer.setSize(element.clientWidth, element.clientHeight);
    element.replaceChildren(renderer.domElement);
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, element.clientWidth / element.clientHeight, 0.1, 100);
    camera.position.set(6, 5, 8);
    scene.add(new THREE.AmbientLight(0xffffff, 1.8));
    const light = new THREE.PointLight(0xd9f071, 16);
    light.position.set(4, 6, 5);
    scene.add(light);
    const grid = new THREE.GridHelper(8, 8, 0x426257, 0x263c35);
    scene.add(grid);
    const maxLoss = Math.max(...decisions.map((item) => item.expected_loss), 1);
    const geometry = new THREE.SphereGeometry(0.12, 16, 12);
    for (const [index, item] of decisions.entries()) {
      const color = item.prediction >= 0.5 ? 0xe47d63 : 0xd9f071;
      const sphere = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({ color, roughness: 0.3 }));
      sphere.position.set(
        (item.prediction - 0.5) * 7,
        Math.min(item.expected_loss / maxLoss, 1) * 3,
        (index / Math.max(decisions.length - 1, 1) - 0.5) * 6,
      );
      scene.add(sphere);
    }
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.addEventListener("change", () => renderer.render(scene, camera));
    const resize = () => {
      if (!element.clientWidth) return;
      camera.aspect = element.clientWidth / element.clientHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(element.clientWidth, element.clientHeight);
      renderer.render(scene, camera);
    };
    const observer = new ResizeObserver(resize);
    observer.observe(element);
    renderer.render(scene, camera);
    return () => {
      observer.disconnect();
      controls.dispose();
      scene.traverse((object) => {
        if (object instanceof THREE.Mesh) {
          object.geometry.dispose();
          const material = object.material;
          if (Array.isArray(material)) material.forEach((item) => item.dispose());
          else material.dispose();
        }
      });
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, [decisions]);

  if (!decisions.length) return <div className="scene-empty">Score an applicant to plot real saved decision records.</div>;
  if (!supported) return <div className="scene-empty">WebGL unavailable. Decision values remain available in the accessible history table.</div>;
  return <div ref={host} className="risk-scene" role="img" aria-label="Interactive 3D plot of saved decisions: probability, illustrative loss, and record sequence." />;
}

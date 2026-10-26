"use client";

import { useFrame } from "@react-three/fiber";
import type { RefObject } from "react";
import * as THREE from "three";

/** Where a label sits, in three.js world coordinates. */
export interface LabelAnchor {
  key: string;
  position: [number, number, number];
}

const WORLD = new THREE.Vector3();
const VIEW = new THREE.Vector3();

/**
 * Inside a <Canvas>: every frame, moves each label element (plain DOM in an overlay the size of
 * the canvas) over its anchor and hides it when the anchor is behind the camera. Replaces drei
 * <Html>, which mounts one React root per label and logs an unmount error in development.
 */
export function LabelProjector({
  anchors,
  elements,
}: {
  anchors: readonly LabelAnchor[];
  elements: RefObject<Map<string, HTMLElement>>;
}) {
  useFrame(({ camera, size }) => {
    for (const { key, position } of anchors) {
      const element = elements.current.get(key);
      if (!element) continue;
      VIEW.set(...position).applyMatrix4(camera.matrixWorldInverse);
      if (VIEW.z >= 0) {
        element.style.visibility = "hidden";
        continue;
      }
      WORLD.set(...position).project(camera);
      element.style.transform = `translate(${((WORLD.x + 1) / 2) * size.width}px, ${((1 - WORLD.y) / 2) * size.height}px) translate(-50%, -50%)`;
      element.style.visibility = "visible";
    }
  });
  return null;
}

/** Ref callback that keeps an overlay element in `elements` under `key` while it is mounted. */
export function labelRef(elements: RefObject<Map<string, HTMLElement>>, key: string) {
  return (element: HTMLElement | null) => {
    if (!element) return;
    elements.current.set(key, element);
    return () => {
      elements.current.delete(key);
    };
  };
}

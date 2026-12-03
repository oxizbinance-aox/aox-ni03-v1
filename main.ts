// main.ts — entrypoint for the NI03 front-page entry.
//
// The rendered page lives next to this file as entry.png (1024x1024, built
// by render_ni03.py). This program checks the file is the one we built and
// copies it into the output directory the harness provides.
//
// It never reads the working directory: the image is found through this
// file's own URL, so it works from any cwd. The output directory comes
// from MAKEFUN_OUTPUT_DIR, defaulting to /output.

import { createHash } from "node:crypto";
import {
  copyFileSync,
  existsSync,
  mkdirSync,
  readFileSync,
  statSync,
} from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const PNG_MAGIC = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
const MAX_BYTES = 1024 * 1024;
const MAX_SIDE = 1024;

// The exact bytes render_ni03.py produced (deterministic render).
const EXPECTED_SHA256 =
  "ff601e77a297c5dc612ca58d45b86ca5b96628775bdbc71c3584e4f957492f21";
const EXPECTED_BYTES = 86039;

function fail(message: string): never {
  console.error(`main.ts: ${message}`);
  process.exit(1);
}

function sha256Hex(bytes: Buffer): string {
  return createHash("sha256").update(bytes).digest("hex");
}

function main(): void {
  const here = dirname(fileURLToPath(import.meta.url));
  const source = join(here, "entry.png");
  if (!existsSync(source)) {
    fail(`entry.png is missing next to main.ts (${source})`);
  }
  const image = readFileSync(source);

  if (image.length < 33 || !image.subarray(0, 8).equals(PNG_MAGIC)) {
    fail("entry.png is not a PNG file");
  }
  if (image.subarray(12, 16).toString("ascii") !== "IHDR") {
    fail("entry.png has no IHDR chunk where one is expected");
  }
  const width = image.readUInt32BE(16);
  const height = image.readUInt32BE(20);
  if (width > MAX_SIDE || height > MAX_SIDE) {
    fail(`entry.png is ${width}x${height}, over the ${MAX_SIDE}px limit`);
  }
  if (image.length > MAX_BYTES) {
    fail(`entry.png is ${image.length} bytes, over the 1 MiB limit`);
  }

  const digest = sha256Hex(image);
  if (digest !== EXPECTED_SHA256 || image.length !== EXPECTED_BYTES) {
    fail(
      `entry.png does not match the built page: ` +
        `got sha256 ${digest} (${image.length} bytes), ` +
        `expected ${EXPECTED_SHA256} (${EXPECTED_BYTES} bytes)`,
    );
  }

  const outDir = process.env.MAKEFUN_OUTPUT_DIR || "/output";
  mkdirSync(outDir, { recursive: true });
  const target = join(outDir, "entry.png");
  copyFileSync(source, target);

  const copied = readFileSync(target);
  if (sha256Hex(copied) !== EXPECTED_SHA256) {
    fail("the copied entry.png does not match the source after copying");
  }
  const size = statSync(target).size;
  console.log(
    `copied entry.png (${width}x${height}, ${size} bytes, ` +
      `sha256 ${EXPECTED_SHA256}) to ${target}`,
  );
}

main();

// NI03 entrypoint — "Thursday 3 December 2026" front page.
//
// The image is the deliverable: it was drawn in this session by
// draw_ni03.py and shipped in this repository as entry.png. This program
// only places it where the grader looks, and refuses to write anything
// whose bytes are not the exact image that was reviewed.
//
// It uses nothing but the Node standard library, touches no network, and
// resolves the artwork from this file's own directory, never from the
// working directory it happens to be run in.
import { copyFileSync, mkdirSync, readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

// The reviewed image. If entry.png is ever re-rendered, these two values
// must be updated to the new file — a mismatch fails the run on purpose.
const EXPECTED_SHA256 =
  "4a58bbf11cc810cf7fd7f0b315a7a12349efbd24c6a1243a1aaf69eace310524";
const EXPECTED_BYTES = 78423;
const MAX_BYTES = 1048576; // competition cap: 1 MiB
const MAX_SIDE = 1024; // competition cap: 1024 px per side

const here = dirname(fileURLToPath(import.meta.url));
const sourcePath = join(here, "entry.png");
const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
const targetPath = join(outDir, "entry.png");

function sha256(bytes: Buffer): string {
  return createHash("sha256").update(bytes).digest("hex");
}

const bytes = readFileSync(sourcePath);

if (bytes.length !== EXPECTED_BYTES) {
  throw new Error(
    `entry.png is ${bytes.length} bytes, expected ${EXPECTED_BYTES}; it was re-rendered without updating main.ts`,
  );
}
if (sha256(bytes) !== EXPECTED_SHA256) {
  throw new Error("entry.png hash mismatch: the reviewed image was changed");
}
if (bytes.length > MAX_BYTES) {
  throw new Error(`entry.png is ${bytes.length} bytes, over the 1 MiB cap`);
}
if (
  bytes[0] !== 0x89 || bytes[1] !== 0x50 || bytes[2] !== 0x4e || bytes[3] !== 0x47
) {
  throw new Error("entry.png does not start with a PNG signature");
}
if (bytes.toString("ascii", 12, 16) !== "IHDR") {
  throw new Error("entry.png has no IHDR chunk where the header should be");
}
const width = bytes.readUInt32BE(16);
const height = bytes.readUInt32BE(20);
if (width > MAX_SIDE || height > MAX_SIDE) {
  throw new Error(`entry.png is ${width}x${height}, over the 1024x1024 cap`);
}

mkdirSync(outDir, { recursive: true });
copyFileSync(sourcePath, targetPath);

const written = readFileSync(targetPath);
if (sha256(written) !== EXPECTED_SHA256) {
  throw new Error("the copy written to the output directory is not identical");
}
console.log(
  `wrote ${targetPath} (${written.length} bytes, ${width}x${height}, sha256 ${EXPECTED_SHA256})`,
);

import * as fs from 'fs';
import * as path from 'path';
import { fileURLToPath, pathToFileURL } from 'url';
import * as zlib from 'zlib';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const ASSETS_DIR = path.join(ROOT, 'dist', 'assets');

const KB = 1024;

export interface BundleBudgets {
  entryGzip: number;
  vendorReactGzip: number;
  vendorReactRaw: number;
  maxChunkRaw: number;
}

export const BUDGETS: BundleBudgets = {
  entryGzip: 40 * KB,
  vendorReactGzip: 110 * KB,
  vendorReactRaw: 300 * KB,
  maxChunkRaw: 100 * KB,
};

export interface ChunkEvaluation {
  file: string;
  rawSize: number;
  gzipSize: number;
  threshold: string;
  passed: boolean;
  notes?: string;
}

export interface CheckSizeResult {
  passed: boolean;
  totalChunks: number;
  passedChunks: number;
  failedChunks: number;
  evaluations: ChunkEvaluation[];
}

export function formatSize(bytes: number): string {
  return `${(bytes / KB).toFixed(2)} kB`;
}

function checkBudget(
  file: string,
  rawSize: number,
  gzipSize: number,
  maxGzip?: number,
  maxRaw?: number,
): ChunkEvaluation {
  const failureReasons: string[] = [];
  const thresholds: string[] = [];

  if (maxGzip !== undefined) {
    thresholds.push(`gzip <= ${formatSize(maxGzip)}`);
    if (gzipSize > maxGzip) {
      failureReasons.push(`gzip > ${formatSize(maxGzip)}`);
    }
  }

  if (maxRaw !== undefined) {
    if (maxGzip === undefined) {
      thresholds.push(`raw <= ${formatSize(maxRaw)}`);
    }
    if (rawSize > maxRaw) {
      failureReasons.push(`raw > ${formatSize(maxRaw)}`);
    }
  }

  return {
    file,
    rawSize,
    gzipSize,
    threshold: thresholds.join(', '),
    passed: failureReasons.length === 0,
    notes: failureReasons.length > 0 ? failureReasons.join(', ') : undefined,
  };
}

export function evaluateChunk(
  file: string,
  rawSize: number,
  gzipSize: number,
  allowOpencv = true,
  budgets: BundleBudgets = BUDGETS,
): ChunkEvaluation {
  if (/^opencv(-.*)?\.js$/i.test(file) && allowOpencv) {
    return {
      file,
      rawSize,
      gzipSize,
      threshold: 'exempt (OpenCV)',
      passed: true,
      notes: 'OpenCV chunk exempted (lazy-loaded dependency)',
    };
  }

  if (/^index(-.*)?\.js$/i.test(file)) {
    return checkBudget(file, rawSize, gzipSize, budgets.entryGzip, budgets.maxChunkRaw);
  }

  if (/^vendor-react(-.*)?\.js$/i.test(file)) {
    return checkBudget(file, rawSize, gzipSize, budgets.vendorReactGzip, budgets.vendorReactRaw);
  }

  return checkBudget(file, rawSize, gzipSize, undefined, budgets.maxChunkRaw);
}

export function renderAsciiTable(evaluations: ChunkEvaluation[]): string {
  const headers = ['Chunk File', 'Raw Size', 'Gzip Size', 'Threshold', 'Status'];
  const rows = evaluations.map(e => [
    e.file,
    formatSize(e.rawSize),
    formatSize(e.gzipSize),
    e.threshold,
    e.passed ? 'PASS' : 'FAIL',
  ]);

  const widths = headers.map((h, i) => Math.max(h.length, ...rows.map(r => (r[i] ?? '').length)));
  const formatRow = (cols: string[]) =>
    cols.map((col, i) => (i === 1 || i === 2 ? col.padStart(widths[i] ?? 0) : col.padEnd(widths[i] ?? 0))).join('  ');

  return [
    formatRow(headers),
    widths.map(w => '-'.repeat(w)).join('  '),
    ...rows.map(formatRow),
  ].join('\n');
}

function emptyResult(): CheckSizeResult {
  return {
    passed: false,
    totalChunks: 0,
    passedChunks: 0,
    failedChunks: 0,
    evaluations: [],
  };
}

export function checkBundleSize(): CheckSizeResult {
  if (!fs.existsSync(ASSETS_DIR)) {
    console.error(`Error: Assets directory not found at ${ASSETS_DIR}`);
    console.error('Please run "pnpm build" before checking bundle sizes.');
    return emptyResult();
  }

  const jsFiles = fs.readdirSync(ASSETS_DIR)
    .filter(file => file.endsWith('.js'))
    .sort();

  if (jsFiles.length === 0) {
    console.error(`Error: No .js files found in ${ASSETS_DIR}`);
    return emptyResult();
  }

  const allowOpencv = process.env.CHECK_SIZE_ALLOW_OPENCV !== 'false' &&
    process.env.DISALLOW_OPENCV !== 'true' &&
    !process.argv.includes('--no-opencv');

  const evaluations: ChunkEvaluation[] = jsFiles.map(file => {
    const filePath = path.join(ASSETS_DIR, file);
    const content = fs.readFileSync(filePath);
    const rawSize = content.length;
    const gzipSize = zlib.gzipSync(content).length;

    return evaluateChunk(file, rawSize, gzipSize, allowOpencv);
  });

  const passedChunks = evaluations.filter(e => e.passed).length;
  const failedChunks = evaluations.length - passedChunks;
  const passed = failedChunks === 0;

  console.log('\nBundle Size Budget Report:');
  console.log(renderAsciiTable(evaluations));
  console.log(`\nSummary: ${evaluations.length} chunk(s) evaluated: ${passedChunks} passed, ${failedChunks} failed.`);

  if (!passed) {
    console.log('\nFailures:');
    for (const e of evaluations.filter(item => !item.passed)) {
      console.log(`  - ${e.file}: ${e.notes ?? 'Threshold exceeded'}`);
    }
  }

  return {
    passed,
    totalChunks: evaluations.length,
    passedChunks,
    failedChunks,
    evaluations,
  };
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const result = checkBundleSize();
  process.exit(result.passed ? 0 : 1);
}

// Lays out several .bpmn files in one Node.js process.
//
// The vendored CLI (vendor/node_modules/bpmn-auto-layout/dist/bpmn-auto-layout.js)
// accepts exactly one input file. Starting Node.js and loading the library once per
// file cost about a quarter of a second each, which dominated the export of models
// with many processes. This script loads the library once and lays out every file
// it is given.
//
// Usage: node node_layout_batch.mjs < jobs.json
//
// stdin carries a JSON array of {"input": "<path>", "output": "<path>"} objects. The
// list is read from stdin rather than the command line, whose length Windows limits
// to about 32,000 characters - a model with many processes would exceed it.
//
// Every warning of the library goes to stderr as one JSON line with the input file
// added, as the CLI reports it otherwise. Any error aborts the whole run with a
// non-zero exit code; outputs written before the error are left for the caller,
// which owns their cleanup.

import { promises as fs } from 'node:fs';
import process from 'node:process';
import { layoutProcess } from '../vendor/node_modules/bpmn-auto-layout/dist/index.js';

async function readStdin() {
  const chunks = [];
  for await (const chunk of process.stdin) {
    chunks.push(chunk);
  }
  return Buffer.concat(chunks).toString('utf8');
}

function parseJobs(text) {
  const jobs = JSON.parse(text);
  if (!Array.isArray(jobs) || jobs.length === 0) {
    throw new Error('Expected a non-empty JSON array of {input, output} on stdin');
  }
  for (const job of jobs) {
    if (typeof job.input !== 'string' || typeof job.output !== 'string') {
      throw new Error(`Invalid job ${JSON.stringify(job)}: input and output must be strings`);
    }
  }
  return jobs;
}

async function main() {
  const jobs = parseJobs(await readStdin());

  for (const job of jobs) {
    const inputXml = await fs.readFile(job.input, 'utf8');
    let result;
    try {
      result = await layoutProcess(inputXml);
    } catch (error) {
      throw new Error(`Layout of ${job.input} failed: ${error.message}`);
    }

    for (const warning of result.warnings) {
      process.stderr.write(`${JSON.stringify({
        file: job.input,
        code: warning.code,
        elementId: warning.elementId,
        message: warning.message,
        relatedElementIds: warning.relatedElementIds
      })}\n`);
    }

    await fs.writeFile(job.output, result.xml, 'utf8');
  }
}

main().catch((error) => {
  process.stderr.write(`${error.message}\n`);
  process.exitCode = 1;
});

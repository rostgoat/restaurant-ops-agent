// Copies the policy documents and the shared corpus into the site as content,
// one section per entry keyed by the label the model cites, so a citation in
// an answer can open the section it refers to. Shared sections sit under
// "shared"; the section heading shapes match SECTION in api/app/policies/chunks.py.
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const data = join(import.meta.dirname, "..", "..", "data");
const HEADING = /^(\d[\w.()/-]*?)\.?\s+(.+)$/;

function read(file, into) {
  let title = file.split("/").pop().replace(/\.md$/, "");
  let section = null;
  let lines = [];
  const flush = () => {
    const body = lines.join("\n").trim();
    const m = section?.match(HEADING);
    if (m && body) {
      into[`${title} §${m[1]}, ${m[2]}`] = { document: title, number: m[1], section: m[2], body };
    }
  };
  for (const line of readFileSync(file, "utf8").split("\n")) {
    if (line.startsWith("## ")) {
      flush();
      section = line.slice(3).trim();
      lines = [];
    } else if (line.startsWith("# ")) {
      title = line.slice(2).trim();
    } else {
      lines.push(line);
    }
  }
  flush();
}

const out = { shared: {} };
const policies = join(data, "policies");
for (const dir of readdirSync(policies).filter((d) => d.startsWith("merchant_"))) {
  const merchantId = dir.replace(/\D/g, "");
  out[merchantId] = {};
  for (const file of readdirSync(join(policies, dir)).filter((f) => f.endsWith(".md"))) {
    read(join(policies, dir, file), out[merchantId]);
  }
}
// The shared corpus is a thousand sections and the site ships this file to
// the browser, so only the shared sections some trace on the site retrieved
// or cited are kept.
const seen = new Set();
const traces = JSON.parse(readFileSync(join(import.meta.dirname, "..", "src", "content", "traces.json"), "utf8"));
for (const run of Object.values(traces)) {
  for (const trace of Object.values(run)) {
    for (const step of trace.steps ?? []) {
      for (const hit of step.detail?.hits ?? []) seen.add(hit.label);
      for (const label of step.detail?.cited ?? []) seen.add(label);
    }
  }
}
const everything = {};
const corpus = join(data, "corpus");
for (const file of readdirSync(corpus).filter((f) => f.endsWith(".md"))) {
  read(join(corpus, file), everything);
}
for (const [label, section] of Object.entries(everything)) {
  if (seen.has(label)) out.shared[label] = section;
}
writeFileSync(join(import.meta.dirname, "..", "src", "content", "policies.json"), JSON.stringify(out, null, 2) + "\n");
console.log(`wrote ${Object.values(out).reduce((n, m) => n + Object.keys(m).length, 0)} sections`);

/** node src/main.ts serve [--port 8080] [--seed N]   |   node src/main.ts worker [--once] */

import { App, serve } from "./app.ts";
import { RequestLog, stderrSink } from "./log.ts";
import { seed } from "./seed.ts";
import { runOnce } from "./worker.ts";

const USAGE = "usage: tally {serve [--port PORT] [--seed SEED], worker [--once]}";

function fail(message: string): never {
  process.stderr.write(`${USAGE}\ntally: error: ${message}\n`);
  process.exit(2);
}

function intArg(args: string[], i: number, name: string): number {
  const v = args[i + 1];
  if (v === undefined) fail(`argument ${name}: expected one argument`);
  if (!/^\s*[+-]?\d+\s*$/.test(v)) fail(`argument ${name}: invalid int value: '${v}'`);
  return Number(v);
}

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function main(argv: string[]): Promise<void> {
  const [cmd, ...rest] = argv;
  if (cmd !== "serve" && cmd !== "worker") {
    fail(cmd === undefined ? "the following arguments are required: cmd" : `argument cmd: invalid choice: '${cmd}'`);
  }
  let port = 8080, seedCount = 0, once = false;
  for (let i = 0; i < rest.length; i++) {
    const a = rest[i];
    if (cmd === "serve" && a === "--port") port = intArg(rest, i++, "--port");
    else if (cmd === "serve" && a === "--seed") seedCount = intArg(rest, i++, "--seed"); // create this many synthetic accounts first
    else if (cmd === "worker" && a === "--once") once = true;
    else fail(`unrecognized arguments: ${rest.slice(i).join(" ")}`);
  }
  const app = new App({ log: new RequestLog(stderrSink) });
  if (cmd === "serve") {
    if (seedCount) seed(app, seedCount);
    console.log(`tally on http://127.0.0.1:${port}  (tokens: alice-token, bob-token, carol-token, admin-token)`);
    serve(app, "127.0.0.1", port);
  } else {
    while (true) {
      runOnce(app);
      if (once) return;
      await sleep(10_000);
    }
  }
}

await main(process.argv.slice(2));

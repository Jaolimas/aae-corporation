import { spawnSync } from "node:child_process";
import { join } from "node:path";
import { python } from "../playwright.config";

/** Desliga e apaga o banco descartável da rodada. */
export default () => { spawnSync(python, [join(import.meta.dirname, "../../tests/e2e_server.py"), "--stop"], { stdio: "ignore", timeout: 40_000 }); };

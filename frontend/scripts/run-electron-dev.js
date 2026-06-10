#!/usr/bin/env node
// Spawns Electron without ELECTRON_RUN_AS_NODE so it runs as a proper Electron app
// (ELECTRON_RUN_AS_NODE=1 is set by VS Code / Claude Code extensions)
const { spawn } = require('child_process');
const electronPath = require('electron');

const env = { ...process.env };
delete env.ELECTRON_RUN_AS_NODE;
env.NODE_ENV = 'development';

const child = spawn(electronPath, ['.'], {
    stdio: 'inherit',
    env,
    cwd: process.cwd(),
});

child.on('exit', (code) => process.exit(code ?? 0));
child.on('error', (err) => { console.error(err); process.exit(1); });

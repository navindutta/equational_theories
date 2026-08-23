'use strict';
const fs = require('fs');
const path = require('path');
const EquationalModelEngine = require('./EquationalModelEngine');

class MarathonIngestor {
    constructor() {
        this.repoDir = path.join(__dirname, '..', 'data', 'repos', 'equational_theories');
        this.equationsPath = path.join(this.repoDir, 'data', 'equations.txt');
        this.mostWantedPath = path.join(this.repoDir, 'data', 'most_wanted.md');
        this.engine = new EquationalModelEngine();
    }

    loadEquations() {
        const raw = fs.readFileSync(this.equationsPath, 'utf8');
        const lines = raw.split('\n');
        const map = new Map();
        for (let i = 0; i < lines.length; i++) {
            if (lines[i].trim()) {
                map.set(i + 1, lines[i].trim());
            }
        }
        return map;
    }

    loadMostWanted(eqMap) {
        const raw = fs.readFileSync(this.mostWantedPath, 'utf8');
        const lines = raw.split('\n');
        const queue = [];

        // Format: * `Equation1` -> `Equation2` (implied by...)
        const regex = /\* `Equation(\d+)` -> `Equation(\d+)`/;

        for (const line of lines) {
            const match = line.match(regex);
            if (match) {
                const idGiven = parseInt(match[1], 10);
                const idRefuted = parseInt(match[2], 10);

                queue.push({
                    eqIdGiven: idGiven,
                    eqStringGiven: eqMap.get(idGiven),
                    eqIdRefuted: idRefuted,
                    eqStringRefuted: eqMap.get(idRefuted)
                });
            }
        }
        return queue;
    }

    async runMarathon() {
        console.log(`[Marathon] Loading equations...`);
        const eqMap = this.loadEquations();
        
        console.log(`[Marathon] Parsing Most Wanted list...`);
        const queue = this.loadMostWanted(eqMap);
        
        console.log(`[Marathon] Found ${queue.length} Most Wanted targets. Beginning marathon...`);

        let successes = 0;
        let timeouts = 0;

        for (let i = 0; i < queue.length; i++) {
            const task = queue[i];
            console.log(`\n--- [Target ${i+1}/${queue.length}] ---`);
            // Searching up to size 5 for the marathon (can take 30s per size = 2 min max per target)
            const res = await this.engine.processImplication(
                task.eqIdGiven, task.eqStringGiven,
                task.eqIdRefuted, task.eqStringRefuted,
                5
            );

            if (res.success) successes++;
            else timeouts++;
        }

        console.log(`\n===========================================`);
        console.log(`[Marathon] COMPLETE!`);
        console.log(`[Marathon] Total Targets: ${queue.length}`);
        console.log(`[Marathon] New Proofs Generated: ${successes}`);
        console.log(`[Marathon] Resistant (Timeouts/Exhausted): ${timeouts}`);
        console.log(`===========================================`);
    }
}

if (require.main === module) {
    const ingestor = new MarathonIngestor();
    ingestor.runMarathon().catch(console.error);
}

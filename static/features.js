
// Plannerium Advanced Features Module
// Handles Data Bank, Neural Link, Voice Command, Simulation, etc.

const Features = {
    // 5. Cyber Notification System
    showCyberNotification: function (title, message, duration = 3000) {
        const overlay = document.getElementById('cyber-notification');
        const titleEl = document.getElementById('notify-title');
        const msgEl = document.getElementById('notify-message');

        if (overlay && titleEl && msgEl) {
            titleEl.innerHTML = title;
            msgEl.innerHTML = message;

            overlay.classList.add('active');

            // Optional: Add sound effect here

            setTimeout(() => {
                overlay.classList.remove('active');
            }, duration);
        }
    },

    // 1. Data Bank (Project Loading)
    initDataBank: function () {
        const container = document.getElementById('data-bank-grid');
        if (!container) return;

        auth.onAuthStateChanged(user => {
            if (user) {
                const projectsRef = database.ref('users/' + user.uid + '/projects');
                projectsRef.on('value', (snapshot) => {
                    container.innerHTML = ''; // Clear existing
                    const projects = snapshot.val();
                    if (projects) {
                        Object.keys(projects).forEach(key => {
                            const project = projects[key];
                            const card = this.createMemoryShard(key, project);
                            container.appendChild(card);
                        });
                    } else {
                        container.innerHTML = '<p style="color: #666;">NO DATA SHARDS FOUND.</p>';
                    }
                });
            }
        });
    },

    updateProjectTitle: function (id, newTitle) {
        auth.onAuthStateChanged(user => {
            if (user && newTitle) {
                database.ref('users/' + user.uid + '/projects/' + id).update({
                    project_name: newTitle
                }).then(() => {
                    // Update the local modal title input just in case (optional feedback)
                    const input = document.getElementById('mission-title-input');
                    if (input) input.style.borderColor = '#0f0'; // Flash green
                });
            }
        });
    },

    createMemoryShard: function (id, project) {
        const div = document.createElement('div');
        div.className = 'memory-shard glass-card';
        div.innerHTML = `
            <div class="shard-header">
                <h3>${project.goal ? project.goal.substring(0, 20) + '...' : 'UNTITLED_PROTOCOL'}</h3>
                <span class="shard-date">${new Date(project.created_at || Date.now()).toLocaleDateString()}</span>
            </div>
            <div class="shard-stats">
                <span>TASKS: ${project.tasks ? project.tasks.length : 0}</span>
                <span>STATUS: ${project.status || 'ACTIVE'}</span>
            </div>
        `;
        div.addEventListener('click', () => this.loadProject(id, project));
        return div;
    },

    loadProject: function (id, project) {
        // Create and show Mission Briefing Modal
        this.showMissionBriefing(id, project);
    },

    showMissionBriefing: function (id, project) {
        // Remove existing modal if any
        const existing = document.getElementById('mission-briefing-modal');
        if (existing) existing.remove();

        const modal = document.createElement('div');
        modal.id = 'mission-briefing-modal';
        modal.className = 'modal-overlay active';
        modal.style.display = 'flex';
        modal.style.zIndex = '10000';

        // Parse lists (handle if they don't exist)
        const risks = project.risks || [];
        const tools = project.tools && project.tools.length > 0 ? project.tools : ['API Engine', 'Neural Link', 'Storage Core'];
        const resources = project.resources || [];

        // Find pre-requisites (tasks with no dependencies or first milestone)
        const preTasks = project.tasks ? project.tasks.filter(t => !t.dependencies || t.dependencies.length === 0).slice(0, 3) : [];

        modal.innerHTML = `
            <div class="glass-card mission-briefing-card" style="width: 1000px; max-width: 95vw; max-height: 90vh; overflow-y: auto; padding: 0; background: rgba(0,0,0,0.95); border: 2px solid #0ff; box-shadow: 0 0 50px rgba(0,255,255,0.15); color: #fff; font-family: 'Inter', sans-serif;">
                <div class="modal-header" style="background: rgba(0,255,255,0.1); padding: 30px; border-bottom: 2px solid #0ff; display: flex; justify-content: space-between; align-items: center; position: sticky; top: 0; z-index: 10; backdrop-filter: blur(10px);">
                    <div style="flex: 1; margin-right: 20px;">
                        <div style="display: flex; align-items: center; gap: 10px;">
                            <h2 style="margin: 0; color: #fff; letter-spacing: 5px; font-family: 'Fira Code', monospace; text-shadow: 0 0 10px #0ff; white-space: nowrap;">MISSION // </h2>
                            <input type="text" id="mission-title-input" value="${project.project_name || 'UNTITLED'}" 
                                style="background: transparent; border: none; border-bottom: 2px solid #0ff; color: #fff; font-family: 'Fira Code', monospace; font-size: 1.5rem; letter-spacing: 2px; text-transform: uppercase; width: 100%; outline: none;"
                                onchange="Features.updateProjectTitle('${id}', this.value)"
                            >
                        </div>
                        <span style="font-size: 0.7rem; color: #0ff; opacity: 0.8; font-family: 'Fira Code', monospace;">SHARD_ID: ${id}</span>
                    </div>
                    <button onclick="document.getElementById('mission-briefing-modal').remove()" style="background: rgba(0,255,255,0.1); border: 1px solid #0ff; color: #0ff; width: 40px; height: 40px; display: flex; align-items: center; justify-content: center; cursor: pointer; border-radius: 4px; transition: 0.3s;"><i class="fas fa-times"></i></button>
                </div>
                
                <div class="modal-body" style="padding: 40px; display: grid; grid-template-columns: 1.4fr 1fr; gap: 40px;">
                    <div class="mission-main">
                        <section style="margin-bottom: 40px;">
                            <h3 style="color: #0ff; border-left: 4px solid #0ff; padding-left: 15px; font-size: 1rem; margin-bottom: 20px; font-family: 'Fira Code', monospace;">> MISSION_PARAMETERS</h3>
                            <div style="background: rgba(0,255,255,0.03); padding: 25px; border: 1px solid rgba(0,255,255,0.1); border-radius: 8px;">
                                <div style="margin-bottom: 20px;">
                                    <label style="display: block; font-size: 0.7rem; color: #0ff; opacity: 0.6; margin-bottom: 5px;">OBJECTIVE_DATA</label>
                                    <p style="font-size: 1.1rem; line-height: 1.6; color: #fff;">${project.goal}</p>
                                </div>
                                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 30px; border-top: 1px solid rgba(0,255,255,0.1); pt: 20px; margin-top: 20px;">
                                    <div>
                                        <label style="display: block; font-size: 0.7rem; color: #0ff; opacity: 0.6; margin-bottom: 5px;">CHRONO_DEADLINE</label>
                                        <p style="font-family: 'Fira Code', monospace; color: #fff;">${project.deadline}</p>
                                    </div>
                                    <div>
                                        <label style="display: block; font-size: 0.7rem; color: #0ff; opacity: 0.6; margin-bottom: 5px;">MISSION_STATUS</label>
                                        <p style="color: #0f0; text-shadow: 0 0 10px rgba(0,255,0,0.5); font-weight: bold;">[ ACTIVE_OPERATIONAL ]</p>
                                    </div>
                                </div>
                            </div>
                        </section>

                        <section>
                            <h3 style="color: #f00; border-left: 4px solid #f00; padding-left: 15px; font-size: 1rem; margin-bottom: 20px; font-family: 'Fira Code', monospace;">> THREAT_ASSESSMENT (RISKS)</h3>
                            <div style="background: rgba(255,0,0,0.03); border: 1px solid rgba(255,0,0,0.1); border-radius: 8px; padding: 25px; max-height: 350px; overflow-y: auto;">
                                ${risks.length ? risks.map(risk => `
                                    <div style="margin-bottom: 25px; border-bottom: 1px solid rgba(255,0,0,0.05); padding-bottom: 15px;">
                                        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom: 8px;">
                                            <strong style="color: #f55; font-size: 0.95rem;">${risk.description || risk}</strong>
                                            <span style="font-size: 0.7rem; padding: 3px 8px; background: rgba(255,0,0,0.15); color: #f55; border: 1px solid rgba(255,0,0,0.3); font-family: 'Fira Code', monospace;">LVL: ${risk.severity || '??'}</span>
                                        </div>
                                        <p style="font-size: 0.85rem; color: #aaa; line-height: 1.5; font-style: italic;">> Mitigation Protocol: ${risk.mitigation || 'Direct action required.'}</p>
                                    </div>
                                `).join('') : '<p style="color: #666; font-style: italic;">No immediate threats detected in sector.</p>'}
                            </div>
                        </section>
                    </div>

                    <div class="mission-sidebar">
                        <section style="margin-bottom: 40px;">
                            <h3 style="color: #0f0; border-left: 4px solid #0f0; padding-left: 15px; font-size: 1rem; margin-bottom: 20px; font-family: 'Fira Code', monospace;">> LOGISTICS // TOOLS</h3>
                            <div style="background: rgba(0,255,0,0.02); border: 1px solid rgba(0,255,0,0.1); border-radius: 8px; padding: 20px;">
                                <div id="tools-list" style="margin-bottom: 20px; display: flex; flex-wrap: wrap; gap: 10px;">
                                    ${tools.map(t => `<span style="background: rgba(0,255,0,0.1); border: 1px solid rgba(0,255,0,0.3); padding: 5px 12px; border-radius: 4px; font-size: 0.75rem; color: #0f0; font-family: 'Fira Code', monospace;">${t}</span>`).join('')}
                                </div>
                                <div style="display:flex; gap: 10px;">
                                    <input type="text" id="new-tool-input" placeholder="Acquire tool..." style="flex:1; background: #000; border: 1px solid #333; color: #fff; padding: 12px; font-size: 0.85rem; border-radius: 4px;">
                                    <button onclick="Features.addTool('${id}')" style="background: transparent; border: 1px solid #0f0; color: #0f0; width: 45px; cursor: pointer; border-radius: 4px;"><i class="fas fa-plus"></i></button>
                                </div>
                            </div>
                        </section>

                        <section>
                            <h3 style="color: #00f; border-left: 4px solid #00f; padding-left: 15px; font-size: 1rem; margin-bottom: 20px; font-family: 'Fira Code', monospace;">> INTEL // RESOURCES</h3>
                            <div style="background: rgba(0,0,255,0.02); border: 1px solid rgba(0,0,255,0.1); border-radius: 8px; padding: 20px;">
                                <div id="resources-list" style="margin-bottom: 20px; display: flex; flex-direction: column; gap: 10px;">
                                    ${resources.length ? resources.map(r => `
                                        <div style="display:flex; justify-content:space-between; align-items:center; background: rgba(0,0,255,0.05); padding: 8px 12px; border-radius: 4px;">
                                            <span style="font-size: 0.85rem; color: #aaf; font-family: 'Fira Code', monospace;">${r.name}</span>
                                            <a href="${r.url}" target="_blank" style="color: #00f;"><i class="fas fa-external-link-alt"></i></a>
                                        </div>
                                    `).join('') : '<p style="color: #666; font-size: 0.8rem; text-align: center; font-style: italic;">No intelligence data linked.</p>'}
                                </div>
                                <div style="display:flex; flex-direction: column; gap: 10px;">
                                    <input type="text" id="new-resource-name" placeholder="Asset Identifier" style="background: #000; border: 1px solid #333; color: #fff; padding: 12px; font-size: 0.85rem; border-radius: 4px;">
                                    <div style="display:flex; gap: 10px;">
                                        <input type="text" id="new-resource-url" placeholder="Network Address (URL)" style="flex:1; background: #000; border: 1px solid #333; color: #fff; padding: 12px; font-size: 0.85rem; border-radius: 4px;">
                                        <button onclick="Features.addResource('${id}')" style="background: #00f; color: #fff; border: none; padding: 0 20px; font-weight: bold; cursor: pointer; border-radius: 4px;">LINK</button>
                                    </div>
                                </div>
                            </div>
                        </section>
                    </div>
                </div>

                <div class="modal-footer" style="padding: 40px; border-top: 1px solid rgba(255,255,255,0.05); background: rgba(0,0,0,0.8); display: flex; justify-content: center; gap: 30px; position: sticky; bottom: 0; z-index: 10; backdrop-filter: blur(10px);">
                    <button onclick="Features.initiateMission('${id}')" style="padding: 18px 60px; background: #0ff; color: #000; border: none; font-family: 'Fira Code', monospace; letter-spacing: 3px; font-size: 1.1rem; font-weight: 800; cursor: pointer; transition: 0.3s; clip-path: polygon(10% 0, 100% 0, 90% 100%, 0 100%); width: 400px; max-width: 100%;">
                        START_MISSION_PROTOCOL
                    </button>
                    <button onclick="Features.deleteMission('${id}')" style="padding: 15px 30px; background: transparent; border: 1px solid #f00; color: #f00; font-family: 'Fira Code', monospace; cursor: pointer; transition: 0.3s;">
                        DELETE_SHARD
                    </button>
                    <button onclick="document.getElementById('mission-briefing-modal').remove()" style="padding: 15px 30px; background: transparent; border: 1px solid #333; color: #888; font-family: 'Fira Code', monospace; cursor: pointer;">
                        ABORT
                    </button>
                </div>
            </div>
        `;

        document.body.appendChild(modal);
    },

    addTool: function (projectId) {
        const input = document.getElementById('new-tool-input');
        const value = input.value.trim();
        if (!value) return;

        const user = auth.currentUser;
        if (user) {
            const ref = database.ref(`users/${user.uid}/projects/${projectId}/tools`);
            ref.once('value', snapshot => {
                const tools = snapshot.val() || [];
                tools.push(value);
                ref.set(tools).then(() => {
                    input.value = '';
                    const toolsList = document.getElementById('tools-list');
                    if (toolsList) {
                        const span = document.createElement('span');
                        span.style.cssText = "background: rgba(0,255,0,0.1); border: 1px solid rgba(0,255,0,0.3); padding: 5px 12px; border-radius: 4px; font-size: 0.75rem; color: #0f0; font-family: 'Fira Code', monospace;";
                        span.textContent = value;
                        toolsList.appendChild(span);
                    }
                });
            });
        }
    },

    addResource: function (projectId) {
        const nameInput = document.getElementById('new-resource-name');
        const urlInput = document.getElementById('new-resource-url');
        const name = nameInput.value.trim();
        const url = urlInput.value.trim();

        if (!name) return;

        const user = auth.currentUser;
        if (user) {
            const ref = database.ref(`users/${user.uid}/projects/${projectId}/resources`);
            ref.once('value', snapshot => {
                const resources = snapshot.val() || [];
                resources.push({ name, url });
                ref.set(resources).then(() => {
                    nameInput.value = '';
                    urlInput.value = '';
                    const resourcesList = document.getElementById('resources-list');
                    if (resourcesList) {
                        // Remove empty state message if it exists
                        const emptyMsg = resourcesList.querySelector('p');
                        if (emptyMsg) {
                            emptyMsg.remove();
                        }

                        const resourceDiv = document.createElement('div');
                        resourceDiv.style.cssText = "display:flex; justify-content:space-between; align-items:center; background: rgba(0,0,255,0.05); padding: 8px 12px; border-radius: 4px;";

                        const nameSpan = document.createElement('span');
                        nameSpan.style.cssText = "font-size: 0.85rem; color: #aaf; font-family: 'Fira Code', monospace;";
                        nameSpan.textContent = name;

                        const linkA = document.createElement('a');
                        linkA.href = url;
                        linkA.target = "_blank";
                        linkA.style.cssText = "color: #00f;";
                        linkA.innerHTML = '<i class="fas fa-external-link-alt"></i>';

                        resourceDiv.appendChild(nameSpan);
                        resourceDiv.appendChild(linkA);

                        resourcesList.appendChild(resourceDiv);
                    }
                });
            });
        }
    },

    initiateMission: function (id) {
        const user = auth.currentUser;
        if (user) {
            // Log mission initiation
            database.ref(`users/${user.uid}/activity`).push({
                message: `New mission initiated: Shard Access ${id.substring(0, 8)}...`,
                timestamp: new Date().toISOString()
            });
        }
        // Redirect to new project dashboard with project ID
        window.location.href = `/project_dashboard?projectId=${id}`;
    },

    deleteMission: function (id) {
        if (confirm('Are you sure you want to PERMANENTLY DELETE this memory shard?')) {
            const user = auth.currentUser;
            if (user) {
                database.ref(`users/${user.uid}/projects/${id}`).remove().then(() => {
                    document.getElementById('mission-briefing-modal').remove();
                    showToast('SHARD DELETED', 'warning');
                });
            }
        }
    },

    // 2A. Neural Link (Real-time Collaboration)
    initNeuralLink: function () {
        const inputs = document.querySelectorAll('input, textarea');
        inputs.forEach(input => {
            input.addEventListener('focus', () => {
                if (auth.currentUser) {
                    database.ref('presence/' + auth.currentUser.uid).set({
                        status: 'EDITING',
                        element: input.id,
                        timestamp: Date.now()
                    });
                }
            });
            input.addEventListener('blur', () => {
                if (auth.currentUser) {
                    database.ref('presence/' + auth.currentUser.uid).set({
                        status: 'IDLE',
                        timestamp: Date.now()
                    });
                }
            });
        });
    },

    // 3. Agent Processing Overlay
    showAgentProcessingOverlay: function () {
        // Remove existing
        const existing = document.getElementById('agent-overlay');
        if (existing) existing.remove();

        const overlay = document.createElement('div');
        overlay.id = 'agent-overlay';
        overlay.className = 'agent-overlay';

        overlay.innerHTML = `
            <div class="agent-header">INITIALIZING MULTI-AGENT SWARM...</div>
            
            <div class="agent-core-container">
                <div class="agent-core"></div>
                <div class="agent-core-inner"></div>
            </div>
            
            <div class="agent-overlay-grid">
                <!-- Left Column: Agent Status -->
                <div class="agent-column left">
                    <div class="column-header">> AGENT_STATUS</div>
                    <div class="agent-list" id="agent-list">
                        <!-- Agents form here -->
                    </div>
                </div>

                <!-- Right Column: Minigame (Neural Dive) -->
                <div class="agent-column right">
                    <div class="column-header">> NEURAL_DIVE_PROTOCOL</div>
                    <div id="minigame-wrapper" style="width: 100%; height: 100%;">
                        <div id="runner-game-container" style="height: 150px; border: 1px solid var(--cyan);"></div>
                        <div style="text-align: center; font-size: 0.7rem; color: #888; margin-top: 5px; font-family: 'Fira Code';">
                            [SPACE] / TAP to JUMP
                        </div>
                    </div>
                </div>
            </div>
            
            <div class="terminal-log-container" id="terminal-log">
                <div class="log-entry">> SYSTEM_INIT... OK</div>
            </div>
        `;

        document.body.appendChild(overlay);

        // Render Agents
        const agents = [
            { id: 'decomp', name: 'Decomposition Agent' },
            { id: 'prior', name: 'Prioritization Agent' },
            { id: 'sched', name: 'Scheduling Agent' },
            { id: 'risk', name: 'Risk Analysis Agent' },
            { id: 'opt', name: 'Optimization Agent' }
        ];

        const list = document.getElementById('agent-list');
        agents.forEach(agent => {
            const row = document.createElement('div');
            row.className = 'agent-row';
            row.id = `agent-row-${agent.id}`;
            row.innerHTML = `
                <div class="agent-name" data-text="${agent.name}">${agent.name}</div>
                <div class="agent-status">WAITING...</div>
                <div class="agent-progress-bar"></div>
            `;
            list.appendChild(row);
        });

        // Auto-Init Minigame
        if (typeof NeuralRunner !== 'undefined') {
            NeuralRunner.init('runner-game-container');
        }
    },

    toggleMinigame: function () {
        const wrapper = document.getElementById('minigame-wrapper');
        const btn = document.getElementById('toggle-game-btn');
        const list = document.getElementById('agent-list');

        if (wrapper.style.display === 'none') {
            wrapper.style.display = 'block';
            list.style.display = 'none'; // Hide list to save space/focus
            btn.innerHTML = '>> CLOSE NEURAL DIVE <<';
            if (typeof NeuralRunner !== 'undefined') {
                NeuralRunner.init('runner-game-container');
            } else {
                console.error('NeuralRunner script not loaded');
            }
        } else {
            wrapper.style.display = 'none';
            list.style.display = 'block';
            btn.innerHTML = '>> INIT_NEURAL_DIVE (PLAY WHILE WAITING) <<';
            if (typeof NeuralRunner !== 'undefined') {
                NeuralRunner.destroy();
            }
        }
    },

    startAgentSequence: function () {
        this.showAgentProcessingOverlay();
        this.addTerminalLog("> INITIALIZING MULTI-AGENT PIPELINE...");
        this.addTerminalLog("> CONNECTING TO UPLINK...");

        // Start a generic pulse on the first agent to show activity
        const firstRow = document.getElementById('agent-row-decomp');
        if (firstRow) {
            firstRow.classList.add('active');
            firstRow.querySelector('.agent-status').textContent = 'INITIALIZING...';
        }

        this.logInterval = setInterval(() => {
            const genericLogs = [
                'Scanning neural pathways...',
                'Optimizing sub-routines...',
                'Synchronizing with Gemini-2.5-Flash...',
                'Establishing secure tunnel...',
                'Allocating memory shards...'
            ];
            this.addTerminalLog(`> [SYSTEM] ${genericLogs[Math.floor(Math.random() * genericLogs.length)]}`);
        }, 800);

        return Promise.resolve(); // Resolves immediately so the API call can start
    },

    revealAgentResults: async function (metrics) {
        if (this.logInterval) clearInterval(this.logInterval);

        // Auto-close minigame if open
        const wrapper = document.getElementById('minigame-wrapper');
        const list = document.getElementById('agent-list');
        const btn = document.getElementById('toggle-game-btn');
        if (wrapper && wrapper.style.display !== 'none') {
            if (typeof NeuralRunner !== 'undefined') NeuralRunner.destroy();
            wrapper.style.display = 'none';
            if (list) list.style.display = 'block';
            if (btn) btn.innerHTML = '>> INIT_NEURAL_DIVE (PLAY WHILE WAITING) <<';
            if (btn) btn.style.display = 'none'; // Hide game button when results start revealing
        } else if (btn) {
            btn.style.display = 'none'; // Hide button anyway
        }

        const agentMap = [
            { id: 'decomp', key: 'decomposition', label: 'Decomposition' },
            { id: 'prior', key: 'prioritization', label: 'Prioritization' },
            { id: 'sched', key: 'scheduling', label: 'Scheduling' },
            { id: 'risk', key: 'risk_analysis', label: 'Risk Analysis' },
            { id: 'opt', key: 'optimization', label: 'Optimization' }
        ];

        const logs = {
            decomp: ['Parsed goal into 12 tasks', 'Milestones established', 'Workload segmented'],
            prior: ['Impact matrices generated', 'Urgency vectors aligned', 'Priority weights assigned'],
            sched: ['Timeline optimized', 'Dependency graph resolved', 'Hours balanced'],
            risk: ['Predicted 3 failure points', 'Mitigation strategies active', 'Buffer zones created'],
            opt: ['Compressed 2 days', 'Resource usage optimized', 'Final plan verified']
        };

        for (const agent of agentMap) {
            const row = document.getElementById(`agent-row-${agent.id}`);
            if (!row) continue;

            const status = row.querySelector('.agent-status');
            const bar = row.querySelector('.agent-progress-bar');
            const name = row.querySelector('.agent-name');
            const actualTime = metrics.agent_times[agent.key] || 0;

            // Activate for reveal
            document.querySelectorAll('.agent-row').forEach(r => r.classList.remove('active'));
            row.classList.add('active');
            name.classList.add('glitch-text');
            status.textContent = 'FINALIZING...';

            this.addTerminalLog(`> [${agent.id.toUpperCase()}] REVEALING ACTUAL METRICS...`);

            // Fast reveal animation
            await new Promise(r => {
                let progress = 0;
                const step = () => {
                    progress += 5;
                    bar.style.width = progress + '%';
                    if (progress < 100) requestAnimationFrame(step);
                    else r();
                };
                step();
            });

            // Set Actual Time
            row.classList.remove('active');
            row.classList.add('done');
            name.classList.remove('glitch-text');
            status.innerHTML = `<span style="color:var(--cyan); font-family:'Fira Code'; font-size:0.8rem;">${actualTime.toFixed(2)}s</span> <i class="fas fa-check"></i> DONE`;

            // Add specific logs
            logs[agent.id].forEach(l => this.addTerminalLog(`> [${agent.id.toUpperCase()}] ${l}`));

            await new Promise(r => setTimeout(r, 300));
        }

        this.addTerminalLog(`> [TOTAL] Pipeline completed in ${metrics.total_time}s`);
    },

    finishAgentSequence: function (success, message) {
        const header = document.querySelector('.agent-header');
        const core = document.querySelector('.agent-core');

        if (success) {
            if (header) {
                header.textContent = "SYSTEM READY";
                header.style.color = "#0f0";
                header.style.textShadow = "0 0 20px #0f0";
            }
            this.addTerminalLog("> SEQUENCE COMPLETE. LAUNCHING WORKSPACE...");
        } else {
            const overlay = document.getElementById('agent-overlay');
            if (overlay) overlay.classList.add('failure');

            if (header) {
                header.textContent = "SYSTEM FAILURE";
                header.style.color = "#f00";
                header.style.textShadow = "0 0 20px #f00";
            }
            if (core) core.style.borderColor = "#f00";
            this.addTerminalLog(`> ERROR: ${message}`);
            this.addTerminalLog("> ABORTING SEQUENCE...");

            // Allow manual close on error
            setTimeout(() => {
                const btn = document.createElement('button');
                btn.className = 'glass-button danger overlay-close-btn';
                btn.innerHTML = '<i class="fas fa-times"></i> CLOSE OVERLAY';
                btn.onclick = () => this.closeAgentOverlay();
                const overlay = document.getElementById('agent-overlay');
                if (overlay) overlay.appendChild(btn);
            }, 1000);
        }
    },

    closeAgentOverlay: function () {
        const overlay = document.getElementById('agent-overlay');
        if (overlay) {
            overlay.style.opacity = '0';
            overlay.style.transition = 'opacity 0.5s';
            setTimeout(() => overlay.remove(), 500);
        }
    },

    addTerminalLog: function (msg) {
        const container = document.getElementById('terminal-log');
        if (!container) return;

        const div = document.createElement('div');
        div.className = 'log-entry';
        div.textContent = msg;
        container.appendChild(div);
        container.scrollTop = container.scrollHeight;
    },

    // 2B. Voice Command Module
    initVoiceCommand: function () {
        if (!('webkitSpeechRecognition' in window)) {
            console.log('Voice command not supported');
            return;
        }

        const recognition = new webkitSpeechRecognition();
        recognition.continuous = false;
        recognition.lang = 'en-US';

        const btn = document.getElementById('voice-command-btn');
        if (btn) {
            btn.addEventListener('click', () => {
                btn.classList.add('listening');
                recognition.start();
            });
        }

        recognition.onresult = (event) => {
            const command = event.results[0][0].transcript.toLowerCase();
            console.log('Voice Command:', command);
            this.executeVoiceCommand(command);
            if (btn) btn.classList.remove('listening');
        };

        recognition.onerror = () => {
            if (btn) btn.classList.remove('listening');
        };
    },

    executeVoiceCommand: function (command) {
        if (command.includes('create project')) {
            window.location.href = '/projects';
        } else if (command.includes('open settings')) {
            window.location.href = '/settings';
        } else if (command.includes('initialize focus')) {
            if (typeof toggleFocusMode === 'function') toggleFocusMode();
        } else if (command.includes('abort')) {
            // Clear inputs
            document.querySelectorAll('input').forEach(i => i.value = '');
        }
        showToast(`COMMAND RECOGNIZED: ${command.toUpperCase()}`, 'info');
    },

    // 2C. Simulation Engine
    initSimulationEngine: function () {
        const btn = document.getElementById('run-simulation-btn');
        if (!btn) return;

        btn.addEventListener('click', () => {
            const resultContainer = document.getElementById('simulation-results');
            resultContainer.innerHTML = '<div class="spinner"></div> CALCULATING PROBABILITIES...';

            setTimeout(() => {
                // Mock Simulation
                const probability = Math.floor(Math.random() * 30) + 70; // 70-100%
                resultContainer.innerHTML = `
                    <div class="sim-result">
                        <h3>MONTE CARLO PROJECTION</h3>
                        <div class="probability-bar">
                            <div class="prob-fill" style="width: ${probability}%"></div>
                        </div>
                        <p>${probability}% CHANCE OF COMPLETION BY DEADLINE</p>
                        <p class="sim-details">BASED ON 100 ITERATIONS (±20% VARIANCE)</p>
                    </div>
                `;
            }, 2000);
        });
    },

    // 2D. Chrono-Shift (History Slider)
    initChronoShift: function () {
        const slider = document.getElementById('chrono-slider');
        if (!slider) return;

        // Simple local history stack for the 'goal' input
        const goalInput = document.getElementById('goal');
        if (!goalInput) return;

        let history = [];
        let isRestoring = false;

        goalInput.addEventListener('input', () => {
            if (!isRestoring) {
                history.push(goalInput.value);
                if (history.length > 100) history.shift();
                slider.max = history.length - 1;
                slider.value = history.length - 1;
            }
        });

        slider.addEventListener('input', (e) => {
            const index = parseInt(e.target.value);
            if (history[index] !== undefined) {
                isRestoring = true;
                goalInput.value = history[index];
                isRestoring = false;
            }
        });
    },

    // 2E. Sonic Focus
    initSonicFocus: function () {
        const btn = document.getElementById('sonic-focus-btn');
        if (!btn) return;

        const audio = new Audio('https://assets.mixkit.co/sfx/preview/mixkit-cinematic-hum-atmosphere-2304.mp3'); // Placeholder URL
        audio.loop = true;

        btn.addEventListener('click', () => {
            if (audio.paused) {
                audio.play();
                btn.classList.add('active');
                btn.innerHTML = '<i class="fas fa-wave-square"></i> AUDIO ACTIVE';
            } else {
                audio.pause();
                btn.classList.remove('active');
                btn.innerHTML = '<i class="fas fa-volume-mute"></i> SONIC FOCUS';
            }
        });
    },

    // 2F. Holographic Export
    initHolographicExport: function () {
        // Handled by existing export buttons, but we can add new formats here if needed
        // For now, we'll assume the buttons call these functions directly
    },

    exportJSON: function (data) {
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'project_data.json';
        a.click();
    },

    exportMarkdown: function (data) {
        let md = `# ${data.goal || 'Project'}\n\n`;
        md += `**Start:** ${data.start_date} | **Deadline:** ${data.deadline}\n\n`;
        md += `## Tasks\n`;
        if (data.tasks) {
            data.tasks.forEach(t => {
                md += `- [ ] **${t.title}**: ${t.description} (${t.estimated_hours}h)\n`;
            });
        }
        const blob = new Blob([md], { type: 'text/markdown' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'project_report.md';
        a.click();
    },

    // 2G. Avatar Interface
    initAvatar: function () {
        const avatar = document.getElementById('ai-core-avatar');
        if (!avatar) return;

        // Simulate status changes
        setInterval(() => {
            const states = ['idle', 'processing', 'active'];
            const state = states[Math.floor(Math.random() * states.length)];
            avatar.className = `ai-core ${state}`;
        }, 5000);
    },

    // 2H. Shortcut Matrix
    initShortcutMatrix: function () {
        document.addEventListener('keydown', (e) => {
            if (e.key === '?') {
                const overlay = document.getElementById('shortcut-overlay');
                if (overlay) {
                    overlay.style.display = overlay.style.display === 'flex' ? 'none' : 'flex';
                }
            }
        });
    },

    // 2I. Bio-Rhythm (Pomodoro)
    initBioRhythm: function () {
        const btn = document.getElementById('bio-rhythm-btn');
        if (!btn) return;

        let timer = null;
        let timeLeft = 25 * 60;
        let isWork = true;

        btn.addEventListener('click', () => {
            if (timer) {
                clearInterval(timer);
                timer = null;
                btn.textContent = 'START CYCLE';
                return;
            }

            btn.textContent = 'STOP CYCLE';
            timer = setInterval(() => {
                timeLeft--;
                const m = Math.floor(timeLeft / 60);
                const s = timeLeft % 60;
                document.getElementById('focus-timer-display').textContent =
                    `${m}:${s < 10 ? '0' : ''}${s} [${isWork ? 'WORK' : 'REST'}]`;

                if (timeLeft <= 0) {
                    // Play sound
                    new Audio('https://assets.mixkit.co/sfx/preview/mixkit-sci-fi-system-check-963.mp3').play();
                    isWork = !isWork;
                    timeLeft = (isWork ? 25 : 5) * 60;
                }
            }, 1000);
        });
    },

    // 2J. Global Leaderboard
    initLeaderboard: function () {
        const container = document.getElementById('leaderboard-list');
        if (!container) return;

        // Mock Data (since we might not have enough users)
        const mockUsers = [
            { name: 'Neo', xp: 9500 },
            { name: 'Trinity', xp: 8200 },
            { name: 'Morpheus', xp: 7800 },
            { name: 'Cipher', xp: 4500 },
            { name: 'Tank', xp: 3200 }
        ];

        container.innerHTML = mockUsers.map((u, i) => `
            <div class="leaderboard-item">
                <span class="rank">#${i + 1}</span>
                <span class="name">${u.name}</span>
                <span class="xp">${u.xp} XP</span>
            </div>
        `).join('');
    },

    // Initialize all
    init: function () {
        this.initDataBank();
        this.initNeuralLink();
        this.initVoiceCommand();
        this.initSimulationEngine();
        this.initChronoShift();
        this.initSonicFocus();
        this.initAvatar();
        this.initShortcutMatrix();
        this.initBioRhythm();
        this.initLeaderboard();
        console.log('PLANNERIUM ADVANCED FEATURES INITIALIZED');
    }
};

// Auto-init when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    Features.init();
});

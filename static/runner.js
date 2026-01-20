
const NeuralRunner = {
    canvas: null,
    ctx: null,
    running: false,
    player: { x: 50, y: 0, width: 20, height: 20, dy: 0, jumpPower: -10, grounded: false },
    obstacles: [],
    frame: 0,
    score: 0,
    speed: 5,
    gravity: 0.6,
    containerId: null,

    init: function (containerId) {
        this.containerId = containerId;
        const container = document.getElementById(containerId);
        if (!container) return;

        container.innerHTML = '';

        this.canvas = document.createElement('canvas');
        this.canvas.width = 600;
        this.canvas.height = 150;
        this.canvas.style.background = 'rgba(0,0,0,0.8)';
        this.canvas.style.border = '1px solid #0f0';
        this.canvas.style.boxShadow = '0 0 20px rgba(0,255,0,0.1)';
        this.canvas.style.width = '100%';
        this.canvas.style.borderRadius = '4px';
        container.appendChild(this.canvas);

        this.ctx = this.canvas.getContext('2d');

        // Controls
        this.boundKeyHandler = this.handleKey.bind(this);
        document.addEventListener('keydown', this.boundKeyHandler);

        this.boundTouchHandler = (e) => {
            e.preventDefault();
            if (this.running) this.jump();
            else if (!this.running && this.frame > 0) this.reset();
        };
        this.canvas.addEventListener('touchstart', this.boundTouchHandler);

        this.reset();
        this.loop();
    },

    destroy: function () {
        this.running = false;
        document.removeEventListener('keydown', this.boundKeyHandler);
        if (this.canvas) this.canvas.removeEventListener('touchstart', this.boundTouchHandler);
    },

    handleKey: function (e) {
        if (e.code === 'Space') {
            e.preventDefault(); // Stop scrolling
            if (this.running) this.jump();
            else if (!this.running && this.frame > 0) this.reset();
        }
    },

    reset: function () {
        this.player.y = this.canvas.height - 20;
        this.player.dy = 0;
        this.obstacles = [];
        this.score = 0;
        this.frame = 0;
        this.running = true;
        this.loop();
    },

    jump: function () {
        if (this.player.grounded) {
            this.player.dy = this.player.jumpPower;
            this.player.grounded = false;
        }
    },

    loop: function () {
        if (!this.running) return;
        requestAnimationFrame(() => this.loop());
        this.update();
        this.draw();
    },

    update: function () {
        this.frame++;
        this.score++;

        // Player Physics
        this.player.y += this.player.dy;
        this.player.dy += this.gravity;

        // Ground Collision
        if (this.player.y > this.canvas.height - 22) {
            this.player.y = this.canvas.height - 22;
            this.player.dy = 0;
            this.player.grounded = true;
        }

        // Obstacles Generation
        if (this.frame % 90 === 0) {
            const height = Math.random() > 0.6 ? 40 : 20;
            this.obstacles.push({
                x: this.canvas.width,
                y: this.canvas.height - height - 2,
                width: 20,
                height: height
            });
        }

        this.obstacles.forEach((obs, i) => {
            obs.x -= this.speed + (this.score / 2000); // Speed up slightly

            // Collision Detection
            if (
                this.player.x < obs.x + obs.width &&
                this.player.x + this.player.width > obs.x &&
                this.player.y < obs.y + obs.height &&
                this.player.y + this.player.height > obs.y
            ) {
                this.gameOver();
            }

            // Remove off-screen
            if (obs.x + obs.width < 0) this.obstacles.splice(i, 1);
        });
    },

    draw: function () {
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);

        // Floor
        this.ctx.fillStyle = '#0f0';
        this.ctx.shadowBlur = 5;
        this.ctx.shadowColor = '#0f0';
        this.ctx.fillRect(0, this.canvas.height - 2, this.canvas.width, 2);

        // Player (Neon Cube)
        this.ctx.fillStyle = '#0ff';
        this.ctx.shadowBlur = 10;
        this.ctx.shadowColor = '#0ff';
        this.ctx.fillRect(this.player.x, this.player.y, this.player.width, this.player.height);

        // Obstacles (Red Spikes)
        this.ctx.fillStyle = '#f00';
        this.ctx.shadowColor = '#f00';
        this.obstacles.forEach(obs => {
            this.ctx.fillRect(obs.x, obs.y, obs.width, obs.height);
        });

        // Score
        this.ctx.fillStyle = '#fff';
        this.ctx.font = '14px "Fira Code"';
        this.ctx.shadowBlur = 0;
        this.ctx.fillText(`NEURAL_DIST: ${Math.floor(this.score)}`, 10, 20);

        if (!this.running) {
            this.ctx.fillStyle = 'rgba(0,0,0,0.8)';
            this.ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);

            this.ctx.fillStyle = '#f00';
            this.ctx.font = '20px "Fira Code"';
            this.ctx.textAlign = 'center';
            this.ctx.fillText('SYNC FAILED', this.canvas.width / 2, this.canvas.height / 2);

            this.ctx.fillStyle = '#fff';
            this.ctx.font = '12px "Fira Code"';
            this.ctx.fillText('[PRESS SPACE TO RETRY]', this.canvas.width / 2, this.canvas.height / 2 + 25);
            this.ctx.textAlign = 'start';
        }
    },

    gameOver: function () {
        this.running = false;
        this.draw(); // Draw game over screen
    }
};

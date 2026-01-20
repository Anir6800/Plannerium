/**
 * Gamification Core Logic for Plannerium
 * Handles EXP, Leveling, and Rank progression
 */

const Gamification = {
    expRewards: {
        'Micro': 5,
        'Minor': 15,
        'Standard': 30,
        'Major': 60,
        'Epic': 150
    },

    rankTitles: [
        { level: 1, title: 'Novice Scripter' },
        { level: 11, title: 'Logic Architect' },
        { level: 31, title: 'Agent Commander' },
        { level: 61, title: 'Systems Overlord' },
        { level: 91, title: 'AI Grandmaster' }
    ],

    userData: {
        level: 1,
        exp: 0,
        tasksCompletedToday: 0,
        lastTaskDate: null
    },

    userId: null,

    init: function (uid) {
        this.userId = uid;
        this.loadProfile();
    },

    loadProfile: function () {
        if (!this.userId) return;
        const ref = database.ref(`users/${this.userId}/profile`);
        ref.on('value', snapshot => {
            const data = snapshot.val();
            if (data) {
                this.userData.level = data.level || 1;
                this.userData.exp = data.exp || 0;
                this.userData.tasksCompletedToday = data.tasksCompletedToday || 0;
                this.userData.lastTaskDate = data.lastTaskDate || null;
                this.updateUI();
            } else {
                // Initialize default profile
                this.saveProfile();
            }
        });
    },

    saveProfile: function () {
        if (!this.userId) return;
        database.ref(`users/${this.userId}/profile`).update({
            level: this.userData.level,
            exp: this.userData.exp,
            tasksCompletedToday: this.userData.tasksCompletedToday,
            lastTaskDate: this.userData.lastTaskDate
        });
    },

    awardTaskEXP: function (taskType, taskTitle = 'Task') {
        let reward = this.expRewards[taskType] || this.expRewards['Standard'];

        // Bonus: Deep Work Streak (+20% for tasks after the 3rd task)
        const today = new Date().toDateString();
        if (this.userData.lastTaskDate !== today) {
            this.userData.tasksCompletedToday = 1;
            this.userData.lastTaskDate = today;
        } else {
            this.userData.tasksCompletedToday++;
        }

        if (this.userData.tasksCompletedToday >= 3) {
            reward = Math.round(reward * 1.2);
            console.log("Deep Work Streak Active! 20% Bonus Applied.");
        }

        // Add Log to Firebase
        if (this.userId) {
            const activityRef = database.ref(`users/${this.userId}/activity`).push();
            activityRef.set({
                message: `Congratulations! You did it: Completed "${taskTitle}" (+${reward} EXP)`,
                timestamp: new Date().toISOString()
            });
        }

        if (typeof showToast === 'function') {
            showToast(`CONGRATULATIONS! YOU DID IT!`, 'success');
        }

        this.addEXP(reward);
    },

    addEXP: function (amount) {
        this.userData.exp += amount;
        let leveledUp = false;

        // Level Up Logic: EXP_required = Level * 100
        while (this.userData.exp >= (this.userData.level * 100)) {
            this.userData.exp -= (this.userData.level * 100);
            this.userData.level++;
            leveledUp = true;
        }

        if (leveledUp) {
            this.showLevelUpNotification();
        }

        this.saveProfile();
        this.updateUI();
    },

    updateUI: function () {
        const levelEls = [document.getElementById('player-level'), document.getElementById('user-level-display')];
        const expValEls = [document.getElementById('exp-value')];
        const expBarEls = [document.getElementById('exp-bar-fill'), document.getElementById('xp-progress-bar')];
        const titleEls = [document.getElementById('player-title')];
        const streakEls = [document.getElementById('streak-indicator')];

        const levelText = this.userData.level < 10 ? '0' + this.userData.level : this.userData.level;
        levelEls.forEach(el => { if (el) el.textContent = el.id === 'user-level-display' ? 'LVL ' + this.userData.level : levelText; });

        const goal = this.userData.level * 100;
        expValEls.forEach(el => { if (el) el.textContent = `${this.userData.exp} / ${goal}`; });

        const percent = (this.userData.exp / goal) * 100;
        expBarEls.forEach(el => { if (el) el.style.width = percent + '%'; });

        if (titleEls[0]) {
            const rank = [...this.rankTitles].reverse().find(r => this.userData.level >= r.level);
            const title = rank ? rank.title.toUpperCase() : 'NOVICE';
            titleEls.forEach(el => { if (el) el.textContent = title; });
        }

        if (streakEls[0]) {
            const content = this.userData.tasksCompletedToday >= 3
                ? `<i class="fas fa-fire" style="color: #ff0; text-shadow: 0 0 10px #ff0;"></i> DEEP WORK STREAK ACTIVE (x1.2)`
                : `<i class="fas fa-fire" style="color: #444;"></i> STREAK: ${this.userData.tasksCompletedToday}/3 TODAY`;
            streakEls.forEach(el => { if (el) el.innerHTML = content; });
        }
    },

    showLevelUpNotification: function () {
        const overlay = document.getElementById('lvl-up-overlay');
        const rankTitle = document.getElementById('new-rank-title');

        if (overlay) {
            const rank = [...this.rankTitles].reverse().find(r => this.userData.level >= r.level);
            if (rankTitle) rankTitle.textContent = rank ? rank.title.toUpperCase() : '';

            overlay.style.display = 'flex';

            // Play sound if possible
            try {
                const audio = new Audio('https://assets.mixkit.co/active_storage/sfx/2013/2013-preview.mp3');
                audio.volume = 0.5;
                audio.play();
            } catch (e) { }

            setTimeout(() => {
                overlay.style.display = 'none';
            }, 4000);
        }
    }
};

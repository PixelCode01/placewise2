// Left-hand panel on the login and register pages: what each role does,
// plus the portal's live numbers from the public stats endpoint.
const AuthPanel = {
    props: { title: { type: String, required: true } },
    template: `
    <div class="auth-panel h-100 d-flex flex-column justify-content-between">
        <div>
            <p class="auth-panel-kicker">Placewise</p>
            <h2 class="auth-panel-title">{{ title }}</h2>
            <ul class="auth-panel-roles">
                <li><strong>Students</strong> apply to drives they are eligible for and follow every stage, from shortlist to offer.</li>
                <li><strong>Companies</strong> post drives, rank and shortlist applicants, and schedule interviews.</li>
                <li><strong>The placement cell</strong> approves companies and drives and keeps the placement record.</li>
            </ul>
        </div>
        <div v-if="stats" class="auth-panel-stats">
            <div><span>{{ stats.active_drives }}</span>open drives</div>
            <div><span>{{ stats.total_companies }}</span>companies</div>
            <div><span>{{ stats.total_placed }}</span>students placed</div>
        </div>
    </div>
    `,
    data() {
        return { stats: null }
    },
    async mounted() {
        try {
            const data = await fetch('/api/auth/public/stats').then(r => r.json())
            if (!data.error) this.stats = data
        } catch (e) {
            // the panel just shows no numbers if the API is unreachable
        }
    }
}

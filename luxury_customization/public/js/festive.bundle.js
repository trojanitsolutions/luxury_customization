// Festive logos, a top bar train and light snow on every desk and website page, plus a heavier
// snowfall and a big train after each login.
// The decoration itself is in public/css/festive.bundle.css, keyed on the class set here.
(() => {
	// Inclusive [month, day] ranges. Edit these to change when each theme shows.
	const CHRISTMAS = { from: [12, 1], to: [12, 26] };
	const NEW_YEAR = { from: [12, 27], to: [1, 7] };

	const LOGIN_COOKIE = "festive_login";
	const FADE_SECONDS = 3;
	// `flakes` is for a window 1280px wide. LIGHT_SNOW is faint, so the page stays easy to read.
	const LOGIN_SNOW = { flakes: 140, opacity: 1, seconds: 15 };
	const LIGHT_SNOW = { flakes: 30, opacity: 0.6, seconds: Infinity };

	const day_key = ([month, day]) => month * 100 + day;

	function in_range(date, { from, to }) {
		const today = day_key([date.getMonth() + 1, date.getDate()]);
		const start = day_key(from);
		const end = day_key(to);
		// A range such as 27 Dec to 7 Jan wraps around the end of the year.
		return start <= end ? today >= start && today <= end : today >= start || today <= end;
	}

	function get_theme(date) {
		if (in_range(date, CHRISTMAS)) return "christmas";
		if (in_range(date, NEW_YEAR)) return "new-year";
		return null;
	}

	function consume_login_flag() {
		const is_new_login = document.cookie.split("; ").includes(`${LOGIN_COOKIE}=1`);
		if (is_new_login) document.cookie = `${LOGIN_COOKIE}=; path=/; max-age=0`;
		return is_new_login;
	}

	function create_flake(width, height) {
		return {
			x: Math.random() * width,
			// Start above the window, so the snow falls in instead of appearing all at once.
			y: -Math.random() * height,
			radius: 1.5 + Math.random() * 3,
			speed: 60 + Math.random() * 90,
			sway: 10 + Math.random() * 25,
			phase: Math.random() * Math.PI * 2,
		};
	}

	function start_snowfall({ flakes: density, opacity, seconds }) {
		const canvas = document.createElement("canvas");
		canvas.className = "festive-snow";
		canvas.setAttribute("aria-hidden", "true");
		document.body.appendChild(canvas);

		const context = canvas.getContext("2d");
		const resize = () => {
			canvas.width = window.innerWidth;
			canvas.height = window.innerHeight;
		};
		resize();
		window.addEventListener("resize", resize);

		const count = Math.round(density * Math.min(1.25, canvas.width / 1280));
		const flakes = Array.from({ length: count }, () =>
			create_flake(canvas.width, canvas.height)
		);
		const started = performance.now();
		let previous = started;

		const draw = (now) => {
			const elapsed = Math.max(0, (now - started) / 1000);
			if (elapsed >= seconds) {
				window.removeEventListener("resize", resize);
				canvas.remove();
				return;
			}
			// Capped, so a tab that was in the background does not make the flakes jump.
			const delta = Math.min(0.05, Math.max(0, (now - previous) / 1000));
			previous = now;

			const is_dark = document.documentElement.getAttribute("data-theme") === "dark";
			context.clearRect(0, 0, canvas.width, canvas.height);
			context.globalAlpha = opacity * Math.min(1, (seconds - elapsed) / FADE_SECONDS);
			// White flakes cannot be seen on the light desk, so they are ice blue there.
			context.fillStyle = is_dark ? "#ffffff" : "#9cc7ee";

			context.beginPath();
			for (const flake of flakes) {
				flake.y += flake.speed * delta;
				if (flake.y > canvas.height + flake.radius) {
					flake.y = -flake.radius;
					flake.x = Math.random() * canvas.width;
				}
				const x = flake.x + Math.sin(elapsed + flake.phase) * flake.sway;
				context.moveTo(x + flake.radius, flake.y);
				context.arc(x, flake.y, flake.radius, 0, Math.PI * 2);
			}
			context.fill();
			requestAnimationFrame(draw);
		};
		requestAnimationFrame(draw);
	}

	// Wagon loads. Each is drawn upwards from y = 0, the wagon's top edge, and centred on x = 0.
	const TREE = `<path d="M-3-6h6v6h-6z" fill="#8a5a2b"/>
		<path d="M0-46l12 16H6l10 13H8l10 13h-36l10-13h-8l10-13h-6z" fill="#1f9d55"/>
		<circle cy="-46" r="4" fill="#ffc53d"/><circle cx="-4" cy="-24" r="2.5" fill="#f43f7f"/>
		<circle cx="6" cy="-11" r="2.5" fill="#ffc53d"/>`;
	const GIFTS = `<path d="M-26-22h26v22h-26z" fill="#7c3aed"/><path d="M-15-22h4v22h-4z" fill="#ffc53d"/>
		<path d="M3-30h23v30H3z" fill="#22a6f2"/><path d="M12-30h5v30h-5zM3-18h23v4H3z" fill="#fff"/>
		<path d="M14-30q-12-10-8-1zM15-30q12-10 8-1z" fill="#f43f7f"/>`;
	const SNOWMAN = `<g fill="#fff" stroke="#b7c9da" stroke-width="1.5">
			<circle cy="-12" r="13"/><circle cy="-32" r="9"/></g>
		<path d="M-10-40h20v3h-20zM-6-50H6v11H-6z" fill="#333"/><path d="M0-32l11 2-11 2z" fill="#f28c28"/>
		<circle cx="-3" cy="-35" r="1.3"/><circle cx="4" cy="-35" r="1.3"/>
		<path d="M-8-25q8 5 16 0v4q-8 5-16 0z" fill="#d9232e"/>`;

	function wagon_loads(theme, date) {
		if (theme === "christmas") return [GIFTS, SNOWMAN, GIFTS, TREE];
		// The New Year theme starts in December, when the year to celebrate is the next one.
		const year = date.getFullYear() + (date.getMonth() === 11 ? 1 : 0);
		return [...String(year)].map(
			(digit) =>
				`<text y="-4" text-anchor="middle" font-size="46" font-weight="800"
					font-family="sans-serif" fill="#ffb020" stroke="#7c3aed" stroke-width="1.5">${digit}</text>`
		);
	}

	const wheel = (x, radius) => `<g transform="translate(${x} ${94 - radius})">
		<g class="festive-wheel"><circle r="${radius}" fill="#3b4252" stroke="#ffc53d" stroke-width="2"/>
		<path d="M${-radius} 0h${radius * 2}M0 ${-radius}v${radius * 2}" stroke="#ffc53d" stroke-width="1.5"/></g></g>`;

	function train_svg(theme, date) {
		const paint = theme === "christmas" ? ["#d9232e", "#1f9d55"] : ["#7c3aed", "#f43f7f"];
		const wagons = wagon_loads(theme, date).map(
			(load, index) => `<g transform="translate(${index * 80} 0)">
				<path d="M70 78h14" stroke="#3b4252" stroke-width="4"/>
				<g transform="translate(37 60)">${load}</g>
				<rect x="4" y="58" width="66" height="25" rx="4" fill="${paint[index % 2]}"/>
				<path d="M4 65h66" stroke="#ffc53d" stroke-width="3"/>
				${wheel(20, 9)}${wheel(54, 9)}</g>`
		);
		const smoke = [0, 1, 2].map(
			(index) =>
				`<circle class="festive-smoke" cx="93" cy="22" r="7" style="animation-delay:-${index * 0.6}s"/>`
		);
		return `<svg xmlns="http://www.w3.org/2000/svg" width="450" height="96" viewBox="0 0 450 96">
			${wagons.join("")}
			<g transform="translate(322 0)">
				${smoke.join("")}
				<path d="M86 28h14l-3 20h-8z" fill="#3b4252"/><path d="M83 24h20v6H83z" fill="#ffc53d"/>
				<path d="M42 44h62q9 0 9 9v29H42z" fill="${paint[0]}"/>
				<path d="M6 24h40v58H6z" fill="${paint[1]}"/><path d="M1 18h50v7H1z" fill="#3b4252"/>
				<rect x="14" y="32" width="24" height="19" rx="3" fill="#ffe9a8"/>
				<path d="M62 44v38M76 44v38" stroke="#ffc53d" stroke-width="3"/>
				<circle cx="113" cy="56" r="5" fill="#ffe066"/><path d="M108 78h6l12 14h-18z" fill="#3b4252"/>
				${wheel(26, 14)}${wheel(66, 10)}${wheel(94, 10)}
			</g></svg>`;
	}

	function start_train(theme, date) {
		const track = document.createElement("div");
		track.className = "festive-track";
		track.setAttribute("aria-hidden", "true");
		track.innerHTML = `<div class="festive-train">${train_svg(theme, date)}</div>`;
		// The wheels and smoke loop for ever, so only the train's own run ends.
		track.addEventListener("animationend", () => track.remove());
		document.body.appendChild(track);
	}

	// The small train in the top bar is a background image, so that it stays behind the title and
	// buttons. The page's CSS does not reach inside an image, so it carries its own animations.
	function set_top_bar_train(theme, date) {
		const style = `<style>
			.festive-wheel { animation: roll 0.9s linear infinite; }
			.festive-smoke { fill: #b8c2cc; transform-box: fill-box; transform-origin: center;
				animation: puff 1.8s ease-out infinite; }
			@keyframes roll { to { transform: rotate(360deg); } }
			@keyframes puff { from { opacity: 0.9; transform: scale(0.5); }
				to { opacity: 0; transform: translate(-45px, -14px) scale(1.5); } }
		</style>`;
		const svg = train_svg(theme, date)
			// Room above the chimney for the smoke.
			.replace('height="96" viewBox="0 0 450 96">', `height="120" viewBox="0 -24 450 120">${style}`);
		document.documentElement.style.setProperty(
			"--festive-top-train",
			`url("data:image/svg+xml,${encodeURIComponent(svg)}")`
		);

		// Every page has its own top bar. Starting them all from the same moment lets the train
		// carry on from where it was when the user opens another page.
		document.addEventListener("animationstart", (event) => {
			if (event.animationName !== "festive-top-ride") return;
			for (const animation of event.target.getAnimations({ subtree: true })) {
				if (animation.animationName === "festive-top-ride") animation.startTime = 0;
			}
		});
	}

	const today = new Date();
	const theme = get_theme(today);
	if (theme) document.documentElement.classList.add("festive", `festive-${theme}`);

	const is_desk = Boolean(window.frappe?.boot?.user);
	const reduced_motion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

	// Website pages leave the login flag for the desk, which is where the big train runs.
	const is_new_login = is_desk && consume_login_flag();
	if (!theme || reduced_motion) return;

	if (!is_desk && !document.querySelector("nav.navbar")) {
		// The login page and other bare website pages have no top bar for the train to run along.
		const strip = document.createElement("div");
		strip.className = "festive-top-strip";
		strip.setAttribute("aria-hidden", "true");
		document.body.appendChild(strip);
	}
	set_top_bar_train(theme, today);
	start_snowfall(LIGHT_SNOW);
	if (is_new_login) {
		start_snowfall(LOGIN_SNOW);
		start_train(theme, today);
	}
})();

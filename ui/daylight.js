// Local clock only. Each change blends across the hour around its boundary.
(() => {
  const sky = document.querySelector(".horizon");
  const names = ["light", "haze", "sky", "upper", "edge", "far", "middle", "near", "forest", "pines", "accent", "date"];
  const phases = [
    // Start hour, sky and terrain colours, workspace accent, date, sun height, night opacity, mist.
    [5,  "ffda91 edaa7f 967e78 526866 273e39 cfa789 8b9380 53756b 335a4d 1b362d b7ebc1 f1cfaa", 65, 0, .46],
    [8,  "fff6c7 a9dfea 6aafcf 487f9c 284d50 a1c9bd 75a89a 488875 29634f 153d33 a5edd3 c4e5f1", 43, 0, 0],
    [16, "ffe298 ff9769 c56462 785571 403949 eb976f b26a66 795562 494454 282c39 f2d59f ffd199", 69, 0, 0],
    [19, "eb9c98 9e72a2 65578e 3c416b 252d43 ac7c96 775f8b 584e78 35385a 22273e d6c7fa e8c9ee", 96, .6, 0],
    [22, "627ca2 3a547e 27395f 192b4a 162235 596e91 405878 304562 223550 14253a b1d8eb c2d6f8", 96, 1, 0],
  ].map(([hour, palette, sunY, night, mist]) => ({
    hour, sunY, night, mist,
    colors: palette.split(" ").map(hex => hex.match(/../g).map(byte => parseInt(byte, 16))),
  }));

  function update() {
    const now = new Date();
    const hour = now.getHours() + now.getMinutes() / 60;
    const next = phases.findIndex(phase => phase.hour > hour - .5);
    const i = next < 0 ? 0 : next;
    const a = phases[(i + phases.length - 1) % phases.length];
    const b = phases[i];
    const t = next < 0 ? 0 : Math.max(0, hour + .5 - b.hour);
    const mix = (x, y) => x + (y - x) * t * t * (3 - 2 * t);
    names.forEach((name, index) => {
      const rgb = a.colors[index].map((v, channel) => Math.round(mix(v, b.colors[index][channel])));
      const target = name === "accent" || name === "date" ? document.body : sky;
      target.style.setProperty("--" + name, "rgb(" + rgb.join(",") + ")");
    });
    const night = mix(a.night, b.night);
    sky.style.setProperty("--night", night);
    sky.style.setProperty("--mist", mix(a.mist, b.mist));
    sky.style.setProperty("--sun-offset", (mix(a.sunY, b.sunY) - 65) + "px");
    sky.style.setProperty("--day", Math.max(0, 1 - night * 1.8));
    sky.querySelector(".meteor").style.display = night > .8 ? "" : "none";
  }

  update();
  setInterval(update, 60_000);
  window.addEventListener("focus", update);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) update(); });
})();

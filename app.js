if (window.isSecureContext && "serviceWorker" in navigator) {
  navigator.serviceWorker.register("./sw.js").catch(error => console.warn("آوا: PWA", error));
}

const install = document.querySelector("#install");
const hint = document.querySelector("#install-hint");
if (install) {
  let promptEvent;
  hint.hidden = matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
  window.addEventListener("beforeinstallprompt", event => {
    event.preventDefault();
    promptEvent = event;
    install.hidden = false;
    hint.hidden = true;
  });
  install.addEventListener("click", async () => {
    const event = promptEvent;
    promptEvent = null;
    install.hidden = true;
    await event.prompt();
    hint.hidden = (await event.userChoice).outcome === "accepted";
  });
  window.addEventListener("appinstalled", () => { install.hidden = hint.hidden = true; });
}

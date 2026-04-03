# cBioPortal Customizations

This directory contains custom UI extensions for your cBioPortal deployment. Each subdirectory corresponds to a customization mechanism.

## Custom Tabs

Add custom tabs to cBioPortal study pages by volume-mounting a modified `index.html` and tab JavaScript files into the container.

### How It Works

cBioPortal supports custom tabs via a `custom_tabs` array injected into `window.rawServerConfig`. The mechanism has three parts:

1. **Custom `index.html`** (Thymeleaf template) — replaces `/cbioportal-webapp/templates/index.html` with a version that defines the `custom_tabs` config and loads each tab's JS files.

2. **Tab JavaScript file** — defines a global mount callback function that renders the tab content.

3. **Compose overlay** — volume-mounts both files into the container.

### Custom `index.html` Modifications

Copy the stock `index.html` from the container and add this block between `window.rawServerConfig = ...` and the `load-frontend.js` script tag:

```javascript
// Must be on rawServerConfig -- the frontend reads from getServerConfig().custom_tabs
window.rawServerConfig.custom_tabs = [
    {
        title: "My Tab",
        id: "customTab1",
        location: "STUDY_PAGE",             // STUDY_PAGE | RESULTS_PAGE | PATIENT_PAGE
        mountCallbackName: "renderMyTab",   // global function name
        pathsToJs: ["/reactapp/custom/my-tab.js"],
        pathsToCSS: [],
        unmountOnHide: false,
        customParameters: {}
    }
];
```

And the script loader (also in `index.html`):

```javascript
window.rawServerConfig.custom_tabs && window.rawServerConfig.custom_tabs.forEach(function(tab){
    if (tab.pathsToJs) {
        tab.pathsToJs.forEach(function(src){
            document.write('<scr'+'ipt type="text/javascript" src="'+ src +'"></sc'+'ript>');
        });
    }
});
```

### Tab JavaScript File

```javascript
window.renderMyTab = function (div, tab, url, store, autorun, isUnmount) {
    if (isUnmount) return;

    // div     -- DOM element to render into
    // tab     -- tab config object (including customParameters)
    // url     -- current page URL
    // store   -- cBioPortal MobX store (study view data, filters, etc.)
    // autorun -- MobX autorun function for reactive updates
};
```

### Compose Overlay

Create a compose overlay (e.g. `custom-tabs.yml`) that mounts the files:

```yaml
services:
  cbioportal:
    volumes:
      - ./customizations/custom-tabs/index.html:/cbioportal-webapp/templates/index.html:ro
      - ./customizations/custom-tabs/my-tab.js:/cbioportal-webapp/reactapp/custom/my-tab.js:ro
```

Then add it to `COMPOSE_FILE` in your `.env`:

```
COMPOSE_FILE=compose.yml:genome-nexus.yml:oncokb.yml:custom-tabs.yml
```

### Important Notes

- The custom `index.html` is **version-coupled** to the cBioPortal image. When upgrading, diff the stock template against your custom version and merge changes.
- Tab JS files are served from `/reactapp/custom/` inside the container.
- Use `rawServerConfig.custom_tabs` (not `frontendConfig.customTabs`) -- the latter is the older v5/v6 mechanism.
- Multiple tabs can be added to the array, each with a unique `id`.

## Landing Page

A fully custom landing page served at `/`, with the cBioPortal app accessible at `/cbioportal/`.

### Files

| File | Purpose |
|---|---|
| `landing-page/index.html` | Main landing page — branding, live stats, news, contact |
| `landing-page/nginx.conf` | Nginx config: serves static files at `/`, proxies `/cbioportal/` to the app |
| `landing-page.yml` | Compose overlay that adds the nginx container |

### How It Works

- An nginx container serves `customizations/landing-page/` as static files at `http://localhost/`
- Requests to `/cbioportal/` are proxied upstream to the cBioPortal container
- The landing page fetches live study/sample counts from `/cbioportal/api/studies` at load time

### Local Dev Usage

Add the overlay to `COMPOSE_FILE` in your `.env`:

```
COMPOSE_FILE=compose.yml:genome-nexus.yml:oncokb.yml:customizations/landing-page.yml
```

Then `docker compose up -d` serves the landing page at `http://localhost/` and the portal at `http://localhost/cbioportal/`.

### Customizing Content

- **News items** — edit the `<ul>` inside `.card.news` in `index.html`
- **About text** — edit the `.card.about` section
- **Branding** — update the header logo and color variables at the top of `<style>`
- **Support email** — search for the placeholder email address and replace with your own

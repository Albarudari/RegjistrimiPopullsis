// Kufijte e Kosoves
const KOSOVO = { north: 43.27, south: 41.85, east: 21.80, west: 20.00 };

async function initMap() {
    // Harta satelitore (Google), e qendruar ne Prishtine
    const map = new google.maps.Map(document.getElementById("map"), {
        center: { lat: 42.6629, lng: 21.1655 },
        zoom: 17,
        mapTypeId: "satellite",
        tilt: 0,
        gestureHandling: "greedy",
        isFractionalZoomEnabled: true,
        streetViewControl: false
    });

    const form = document.getElementById("search-form");
    const input = document.getElementById("search-input");
    const list = document.getElementById("search-suggestions");
    const message = document.getElementById("search-message");

    let suggestions = [];   // rezultatet aktuale
    let activeIndex = -1;   // sugjerimi i zgjedhur me shigjeta
    let timer = null;       // pret derisa perdoruesi te ndalet se shkruari

    // --- Merr sugjerimet nga Photon (OpenStreetMap, falas) ---
    async function fetchSuggestions(text) {
        const url = "https://photon.komoot.io/api/?limit=5&lang=en"
                  + "&bbox=" + [KOSOVO.west, KOSOVO.south, KOSOVO.east, KOSOVO.north].join(",")
                  + "&q=" + encodeURIComponent(text);

        const response = await fetch(url);
        const data = await response.json();
        return data.features;
    }

    // Teksti qe shfaqet per secilin sugjerim
    function labelOf(feature) {
        const p = feature.properties;
        const street = [p.street, p.housenumber].filter(Boolean).join(" ");
        const title = p.name || street || p.city || "Unknown place";
        const details = [p.name ? street : "", p.city || p.county, p.country]
            .filter(Boolean).join(", ");
        return { title, details };
    }

    // --- Shfaq listen e sugjerimeve ---
    function showSuggestions(features) {
        suggestions = features;
        activeIndex = -1;
        list.innerHTML = "";

        features.forEach((feature, index) => {
            const { title, details } = labelOf(feature);
            const li = document.createElement("li");
            li.textContent = title;

            if (details) {
                const small = document.createElement("small");
                small.textContent = details;
                li.appendChild(small);
            }

            li.addEventListener("mousedown", (e) => {
                e.preventDefault();          // mos e humb fokusin para klikimit
                selectPlace(index);
            });
            list.appendChild(li);
        });
    }

    function clearSuggestions() {
        list.innerHTML = "";
        suggestions = [];
        activeIndex = -1;
    }

    // --- Leviz harten te vendi i zgjedhur ---
    function selectPlace(index) {
        const feature = suggestions[index];
        if (!feature) return;

        const { title, details } = labelOf(feature);
        input.value = title;
        message.textContent = [title, details].filter(Boolean).join(", ");

        const extent = feature.properties.extent;   // [perendim, veri, lindje, jug]
        if (extent) {
            map.fitBounds({ west: extent[0], north: extent[1], east: extent[2], south: extent[3] });
            if (map.getZoom() > 19) map.setZoom(19);
        } else {
            const [lng, lat] = feature.geometry.coordinates;
            map.setCenter({ lat, lng });
            map.setZoom(19);
        }

        clearSuggestions();
    }

    // --- Gjate shkrimit: kerko pas 300 ms pauze ---
    input.addEventListener("input", () => {
        clearTimeout(timer);
        const text = input.value.trim();

        if (text.length < 3) {               // te pakten 3 shkronja
            clearSuggestions();
            return;
        }

        timer = setTimeout(async () => {
            try {
                const features = await fetchSuggestions(text);
                showSuggestions(features);
                message.textContent = features.length ? "" : "No results in Kosovo.";
            } catch (error) {
                console.error("Search error:", error);
            }
        }, 300);
    });

    // --- Shigjetat lart/poshte dhe Escape ---
    input.addEventListener("keydown", (e) => {
        const items = list.querySelectorAll("li");
        if (!items.length) return;

        if (e.key === "ArrowDown") {
            e.preventDefault();
            activeIndex = (activeIndex + 1) % items.length;
        } else if (e.key === "ArrowUp") {
            e.preventDefault();
            activeIndex = (activeIndex - 1 + items.length) % items.length;
        } else if (e.key === "Escape") {
            clearSuggestions();
            return;
        } else {
            return;
        }

        items.forEach((li, i) => li.classList.toggle("active", i === activeIndex));
    });

    // --- Enter ose butoni Search ---
    form.addEventListener("submit", async (e) => {
        e.preventDefault();

        // Nese nuk ka sugjerime ende, kerko tani
        if (!suggestions.length && input.value.trim()) {
            try {
                showSuggestions(await fetchSuggestions(input.value.trim()));
            } catch (error) {
                console.error("Search error:", error);
            }
        }

        if (!suggestions.length) {
            message.textContent = "Location not found in Kosovo. Try a street, neighbourhood or city.";
            return;
        }

        selectPlace(activeIndex >= 0 ? activeIndex : 0);   // i zgjedhuri, ose i pari
    });

    // Fsheh listen kur klikon jashte
    input.addEventListener("blur", () => setTimeout(clearSuggestions, 150));
}

window.initMap = initMap;
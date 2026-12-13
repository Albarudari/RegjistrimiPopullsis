// Qendra e Prishtines
const PRISHTINA = { lat: 42.6629, lng: 21.1655 };

// Llojet e rezultateve qe jane adrese e sakte (me numer / ndertese)
const EXACT_TYPES = ["street_address", "premise", "subpremise"];

// Shenja kur pini levizet me dore
const MOVED_NOTE = " (pin moved manually)";

// Teksti kur pini vendoset te vendndodhja e perdoruesit
const MY_LOCATION = "Your current location";
// Teksti kur pini vendoset me klik ne harte
const PICKED = "Selected on the map";

async function initMap() {
    const { Map, InfoWindow } = await google.maps.importLibrary("maps");
    const { AdvancedMarkerElement } = await google.maps.importLibrary("marker");
    const { PlaceAutocompleteElement } = await google.maps.importLibrary("places");

    // --- Harta satelitore (si me pare) ---
    const map = new Map(document.getElementById("map"), {
        center: PRISHTINA,
        zoom: 17,
        mapTypeId: "satellite",
        tilt: 0,
        gestureHandling: "greedy",
        isFractionalZoomEnabled: true,
        streetViewControl: false,
        mapTypeControl: false,          // Map / Satellite i kemi tonat
        fullscreenControl: false,       // harta e ze krejt faqen
        mapId: "DEMO_MAP_ID"            // nevojitet per pinin e ri (AdvancedMarker)
    });

    const message = document.getElementById("search-message");
    const coordinates = document.getElementById("coordinates");
    const infoWindow = new InfoWindow();

    let marker = null;          // nje pin i vetem
    let currentAddress = "";    // adresa qe shfaqet kur klikohet pini
    let currentParts = {};      // komuna, vendbanimi, rruga, numri (prej Google)

    // --- Mesazhet ---
    function showMessage(text, isError = false) {
        message.textContent = text;
        message.classList.toggle("error", isError);
    }

    // --- Shfaq latitude / longitude ---
    function showCoordinates(position) {
        const lat = typeof position.lat === "function" ? position.lat() : position.lat;
        const lng = typeof position.lng === "function" ? position.lng() : position.lng;
        coordinates.textContent = `Latitude: ${lat.toFixed(6)}, Longitude: ${lng.toFixed(6)}`;
    }

    // --- Shiriti poshte hartes ---
    const bar = document.getElementById("property-bar");
    const barAddress = document.getElementById("property-bar-address");
    const barCoords = document.getElementById("property-bar-coords");

    function showBar() {
        const lat = typeof marker.position.lat === "function" ? marker.position.lat() : marker.position.lat;
        const lng = typeof marker.position.lng === "function" ? marker.position.lng() : marker.position.lng;
        barAddress.textContent = currentAddress;
        barCoords.textContent = `${lat.toFixed(6)}, ${lng.toFixed(6)} · Not registered yet`;
        bar.hidden = false;
    }

    function hideBar() {
        bar.hidden = true;
    }

    document.getElementById("property-bar-close").addEventListener("click", hideBar);

    // "Register property": i qon te dhenat e pinit te hapi 1
    document.getElementById("property-bar-btn").addEventListener("click", () => {
        const lat = typeof marker.position.lat === "function" ? marker.position.lat() : marker.position.lat;
        const lng = typeof marker.position.lng === "function" ? marker.position.lng() : marker.position.lng;
        const moved = currentAddress.endsWith(MOVED_NOTE);

        const form = document.getElementById("building-start");
        const cleanAddress = currentAddress.replace(MOVED_NOTE, "");
        // "Your current location" s'eshte adrese, qojme koordinatat ne vend te saj
                form.address.value = (cleanAddress === MY_LOCATION || cleanAddress === PICKED)
            ? `Location ${lat.toFixed(6)}, ${lng.toFixed(6)}`
            : cleanAddress;
        form.municipality.value = currentParts.municipality || "";
        form.settlement.value = currentParts.settlement || "";
        form.street.value = currentParts.street || "";
        form.house_number.value = currentParts.house_number || "";
        form.latitude.value = lat.toFixed(6);
        form.longitude.value = lng.toFixed(6);
        form.pin_moved.value = moved ? "true" : "false";
        form.submit();
    });

    // --- Vendos ose zhvendos pinin ---
    function placeMarker(position, address) {
        currentAddress = address;

        if (!marker) {
            // Krijohet vetem heren e pare
            marker = new AdvancedMarkerElement({
                map,
                position,
                title: address,
                gmpDraggable: true          // perdoruesi mund ta levize
            });

            // Klik ne pin: shfaq shiritin poshte
            marker.addListener("click", () => {
                showBar();
            });

            // Pini u levize me dore
            marker.addListener("dragend", () => {
                infoWindow.close();
                hideBar();
                showCoordinates(marker.position);
                if (!currentAddress.endsWith(MOVED_NOTE)) {
                    currentAddress += MOVED_NOTE;
                }
                showMessage("Pin moved manually. Coordinates updated.");
            });
        } else {
            // Kerkim i ri: zhvendos pinin ekzistues
            marker.position = position;
            marker.title = address;
        }

        infoWindow.close();
        hideBar();
        showCoordinates(position);
    }

    // --- Klik ne harte: pini vendoset aty ku klikon ---
    const { Geocoder } = await google.maps.importLibrary("geocoding");
    const geocoder = new Geocoder();

    map.addListener("click", async (event) => {
        if (event.placeId) event.stop();     // mos e hap dritaren e Google per dyqane etj.

        const clicked = event.latLng;
        currentParts = {};
        placeMarker(clicked, PICKED);
        showMessage("Pin placed. Looking for the address...");

        // provojme me e gjet adresen e atij vendi
        try {
            const { results } = await geocoder.geocode({ location: clicked });
            if (results && results.length) {
                const parts = results[0].address_components || [];
                const part = (type) => {
                    const found = parts.find(p => p.types.includes(type));
                    return found ? found.long_name : "";
                };
                currentParts = {
                    municipality: part("locality") || part("administrative_area_level_2"),
                    settlement: part("sublocality") || part("locality"),
                    street: part("route"),
                    house_number: part("street_number"),
                };
                currentAddress = results[0].formatted_address;
                marker.title = currentAddress;
            }
            showMessage("Pin placed. Drag it if needed, then click Register property.");
        } catch (error) {
            // pa adrese: mbeten koordinatat, rruga plotesohet ne hapin 1
            console.error("Geocoder error:", error);
            showMessage("Pin placed. Address not found, the coordinates will be used.");
        }

        showBar();
    });

    // --- Butonat Map / Satellite ---
    const typeButtons = document.querySelectorAll(".map-types button");
    typeButtons.forEach(btn => {
        btn.addEventListener("click", () => {
            map.setMapTypeId(btn.dataset.type);
            typeButtons.forEach(b => b.classList.toggle("active", b === btn));
        });
    });

    // --- Butoni portokalli: vendndodhja e perdoruesit ---
    document.getElementById("locate-btn").addEventListener("click", () => {
        if (!navigator.geolocation) {
            showMessage("Your browser does not support location.", true);
            return;
        }
        showMessage("Finding your location...");
        navigator.geolocation.getCurrentPosition(
            (pos) => {
                const here = { lat: pos.coords.latitude, lng: pos.coords.longitude };
                currentParts = {};      // pa adrese nga Google, plotesohet ne hapin 1
                map.setCenter(here);
                map.setZoom(19);
                placeMarker(here, MY_LOCATION);
                showMessage("Pin placed at your location. Drag it to the exact building if needed.");
            },
            () => showMessage("Could not get your location. Allow location in the browser or search the address.", true),
            { enableHighAccuracy: true, timeout: 10000 }
        );
    });

    // --- Kerkimi (Google Places Autocomplete, versioni i ri) ---
    const autocomplete = new PlaceAutocompleteElement({
        locationBias: { center: PRISHTINA, radius: 15000 }   // perparesi per Prishtinen
    });
    autocomplete.placeholder = "Search address (e.g. Rr. Bill Clinton, Prishtina)";
    document.getElementById("search-box").appendChild(autocomplete);

        // sapo shkruan ose fshin ne kerkim, hiqe shiritin poshte dhe mesazhin "Found"
    autocomplete.addEventListener("input", () => {
        hideBar();
        showMessage("");
        coordinates.textContent = "";
    });

    // Kur zgjidhet nje adrese nga sugjerimet
    async function handlePlace(place) {
        hideBar();
        showMessage("Loading location...");

        try {
            await place.fetchFields({
                fields: ["displayName", "formattedAddress", "location", "viewport", "types", "addressComponents"]
            });
        } catch (error) {
            console.error("Place details error:", error);
            showMessage("Google could not load this address. Please try another one.", true);
            return;
        }

        // Pa koordinata nga Google = nuk u gjet (nuk shpikim koordinata)
        if (!place.location) {
            showMessage("Address not found by Google. Please try another address.", true);
            return;
        }

        const address = place.formattedAddress || place.displayName || "Selected location";
        const isExact = (place.types || []).some(type => EXACT_TYPES.includes(type));

        // pjeset e adreses per pyetjen 1
        const parts = place.addressComponents || [];
        const part = (type) => {
            const found = parts.find(p => p.types.includes(type));
            return found ? found.longText : "";
        };
        currentParts = {
            municipality: part("locality") || part("administrative_area_level_2"),
            settlement: part("sublocality") || part("locality"),
            street: part("route"),
            house_number: part("street_number"),
        };

        if (isExact) {
            // Adresa e sakte: afer, qe prona te shihet qarte
            map.setCenter(place.location);
            map.setZoom(20);
            showMessage("Found: " + address);
        } else {
            // Vetem rruga / lagjja / qyteti: Google nuk e ka numrin e sakte
            if (place.viewport) {
                map.fitBounds(place.viewport);
            } else {
                map.setCenter(place.location);
                map.setZoom(18);
            }
            showMessage("Google found only an approximate location: " + address +
                        ". Drag the pin to the exact building.");
        }

        placeMarker(place.location, address);
    }

    // Versioni aktual i Google Maps
    autocomplete.addEventListener("gmp-select", ({ placePrediction }) => {
        handlePlace(placePrediction.toPlace());
    });

    // Versioni me i vjeter (rezerve)
    autocomplete.addEventListener("gmp-placeselect", ({ place }) => {
        handlePlace(place);
    });

    // Gabim nga Google (p.sh. API jo aktive ose pa billing)
    const onError = (event) => {
        console.error("Places error:", event);
        showMessage("Address search is not available. Check that Places API (New) is enabled for your API key.", true);
    };
    autocomplete.addEventListener("gmp-error", onError);
    autocomplete.addEventListener("gmp-requesterror", onError);
}

window.initMap = initMap;
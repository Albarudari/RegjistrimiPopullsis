async function initMap() {
    // Harta satelitore, e qendruar ne Prishtine
    const map = new google.maps.Map(document.getElementById("map"), {
        center: { lat: 42.6629, lng: 21.1655 },
        zoom: 17,
        mapTypeId: "satellite",
        tilt: 0,
        gestureHandling: "greedy",
        isFractionalZoomEnabled: true,
        streetViewControl: false
    });

    // --- Kerkimi i adreses / lokacionit ---
    const { PlaceAutocompleteElement } = await google.maps.importLibrary("places");

    const search = new PlaceAutocompleteElement({
        locationBias: { north: 43.27, south: 41.85, east: 21.80, west: 20.00 }
    });
    search.placeholder = "Search address or place...";
    document.getElementById("search-box").appendChild(search);

    // Leviz harten te vendi i zgjedhur
    async function goToPlace(place) {
        try {
            await place.fetchFields({ fields: ["location", "viewport"] });

            if (place.viewport) {
                map.fitBounds(place.viewport);   // zona (p.sh. qyteti)
            } else if (place.location) {
                map.setCenter(place.location);   // adresa
                map.setZoom(19);
            }
        } catch (error) {
            console.error("Lokacioni nuk u gjet:", error);
        }
    }

    // Versioni i ri i Google Maps
    search.addEventListener("gmp-select", (event) => {
        goToPlace(event.placePrediction.toPlace());
    });

    // Versioni me i vjeter i Google Maps
    search.addEventListener("gmp-placeselect", (event) => {
        goToPlace(event.place);
    });
}

window.initMap = initMap;
document.addEventListener('DOMContentLoaded', () => {
    // Default coordinates: Geographic center of contiguous US [39.8283, -98.5795]
    const defaultCoords = [39.8283, -98.5795];
    const defaultZoom = 4;

    // Initialize the map, disable default zoom control since we have custom ones
    const map = L.map('map', {
        zoomControl: false,
        keyboard: false // We will handle keyboard explicitly
    }).setView(defaultCoords, defaultZoom);

    // Add OpenStreetMap Carto tiles
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(map);

    // Zoom Buttons
    const btnZoomIn = document.getElementById('zoom-in');
    const btnZoomOut = document.getElementById('zoom-out');

    btnZoomIn.addEventListener('click', () => {
        map.zoomIn();
    });

    btnZoomOut.addEventListener('click', () => {
        map.zoomOut();
    });

    // Draw Controls
    let drawingMode = false;
    let firstPoint = null;
    let currentRectangle = null;

    const btnDraw = document.getElementById('draw-rect');
    const btnZoomRect = document.getElementById('zoom-rect');
    const btnGenerateStl = document.getElementById('generate-stl');
    const btnClear = document.getElementById('clear-rect');

    btnDraw.addEventListener('click', () => {
        drawingMode = !drawingMode;
        if (drawingMode) {
            btnDraw.classList.add('active');
            map.getContainer().style.cursor = 'crosshair';
            firstPoint = null; // Reset first point if re-entering draw mode
        } else {
            btnDraw.classList.remove('active');
            map.getContainer().style.cursor = '';
            firstPoint = null;
        }
    });

    btnZoomRect.addEventListener('click', () => {
        if (currentRectangle) {
            map.fitBounds(currentRectangle.getBounds());
        }
    });

    btnGenerateStl.addEventListener('click', () => {
        if (!currentRectangle) {
            alert('Please draw a rectangle first to generate an STL.');
            return;
        }

        const bounds = currentRectangle.getBounds();
        const south = bounds.getSouth();
        const north = bounds.getNorth();
        const west = bounds.getWest();
        const east = bounds.getEast();

        let modelName = prompt("Enter a name for your 3D model:", "terrain");
        if (modelName === null) {
            return; // User cancelled
        }
        modelName = modelName.trim() || "terrain";

        // Trigger download via our Flask backend
        window.location.href = `/generate_stl?south=${south}&north=${north}&west=${west}&east=${east}&name=${encodeURIComponent(modelName)}`;
    });

    btnClear.addEventListener('click', () => {
        if (currentRectangle) {
            map.removeLayer(currentRectangle);
            currentRectangle = null;
        }
        firstPoint = null;
        drawingMode = false;
        btnDraw.classList.remove('active');
        map.getContainer().style.cursor = '';
    });

    map.on('click', (e) => {
        if (!drawingMode) return;
        
        if (!firstPoint) {
            firstPoint = e.latlng;
        } else {
            const bounds = [firstPoint, e.latlng];
            if (currentRectangle) {
                map.removeLayer(currentRectangle);
            }
            
            // Draw translucent yellow rectangle
            currentRectangle = L.rectangle(bounds, {
                color: "#eab308", // Yellow border
                weight: 2,
                fillColor: "#fef08a", // Light yellow fill
                fillOpacity: 0.5    // Translucent
            }).addTo(map);
            
            // Reset state
            drawingMode = false;
            btnDraw.classList.remove('active');
            map.getContainer().style.cursor = '';
            firstPoint = null;
        }
    });

    // Keyboard Shortcuts
    document.addEventListener('keydown', (e) => {
        // Prevent default actions for specific keys if needed, but usually okay

        // Zoom In: + or = 
        if (e.key === '+' || e.key === '=') {
            map.zoomIn();
        }

        // Zoom Out: - or _
        if (e.key === '-' || e.key === '_') {
            map.zoomOut();
        }

        // Panning (Arrow Keys)
        const panOffset = 100; // pixels to pan
        if (e.key === 'ArrowUp') {
            map.panBy([0, -panOffset]);
        } else if (e.key === 'ArrowDown') {
            map.panBy([0, panOffset]);
        } else if (e.key === 'ArrowLeft') {
            map.panBy([-panOffset, 0]);
        } else if (e.key === 'ArrowRight') {
            map.panBy([panOffset, 0]);
        }
    });
});

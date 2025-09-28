let currentZoom = 12;
let mapCenter = { lat: 6.927195307617554, lon: 79.86111194599083 };
let mapFigure = null;  // Store the map figure globally for later updates

// Get the geojson data passed from Flask
const geojsonData = JSON.parse(document.getElementById('geojson-data').textContent);

function renderMap(eventArray = [], selectedIndex = null) {
    // Extract latitudes, longitudes, and other event details from the array
    const latitudes = eventArray.map(event => event.latitude);
    const longitudes = eventArray.map(event => event.longitude);
    let sIndex = parseInt(selectedIndex, 10)

    // Set marker colors, highlighting the selected event (if any)
    const markerColors = eventArray.map((event, index) =>
        index === sIndex ? 'yellow' : 'blue'  // Red for selected, blue for others
    );

    const fig = {
        data: [
            {
                type: "choroplethmapbox",
                geojson: geojsonData,
                locations: geojsonData.features.map(feature => feature.properties.ADM3_PCODE),
                z: Array(geojsonData.features.length).fill(0),
                colorscale: [[0, 'rgba(0, 0, 0, 0)'], [1, 'rgba(0, 0, 0, 0)']],
                marker: {
                    line: { width: 2, color: "blue" }
                },
                showscale: false
            },
            {
                type: "scattermapbox",
                lat: latitudes,  // Extracted latitudes from eventArray
                lon: longitudes,  // Extracted longitudes from eventArray
                mode: "markers",
                marker: {
                    color: markerColors,  // Use the updated colors (red for selected, blue for others)
                    size: 40,  // Large marker size
                    symbol: 'circle',  // Circle shape for the marker
                    line: {
                        width: 2,  // Blue outline width
                        color: "blue"  // Blue outline color
                    },
                    opacity: 1  // Ensure opacity is not affecting the outline
                },
                // Detailed hover text for each marker
                text: eventArray.map(event =>
                    `<b>Event:</b> ${event.title || 'Unknown Event'}<br>
                     <b>Date:</b> ${event.date || 'Unknown Date'}<br>
                     <b>Location:</b> <a href="${event.url || '#'}" target="_blank">${event.location || 'No location available'}</a>`
                ),
                hoverinfo: "text"
            }
        ],
        layout: {
            mapbox: {
                style: "open-street-map",
                zoom: selectedIndex !== null ? 14 : currentZoom,
                center: selectedIndex !== null ? { lat: eventArray[selectedIndex].latitude, lon: eventArray[selectedIndex].longitude } : mapCenter,
                accesstoken: "your_mapbox_token_here"
            },
            margin: { t: 0, b: 0, l: 0, r: 0 },
            scrollZoom: true  // Enable scroll zooming
        }
    };

    // Render or update the Plotly map in the container
    if (mapFigure) {
        Plotly.react('map-container', fig.data, fig.layout);  // Update the map with new data
    } else {
        mapFigure = fig;
        Plotly.newPlot('map-container', fig.data, fig.layout);  // First-time rendering
    }
}

// Fetch events and update the dropdown and map markers
function fetchEvents() {
    fetch('/fetch-events', { method: 'POST' })
        .then(response => response.json())
        .then(data => {
            // Update the DOM with the fetched event data
            const eventSelect = document.getElementById("event-select");
            eventSelect.innerHTML = "";  // Clear any existing options

            // Prepare an array to hold all event objects
            const eventArray = [];

            data.forEach((event, index) => {
                const option = document.createElement("option");

                // Set the option value to the index of the event in the array
                option.value = index;

                // Display the event title in the dropdown
                option.text = `Event: ${event.title}, Date: ${event.date}`;

                // Append option to the select element
                eventSelect.appendChild(option);

                // Add the entire event object to the eventArray
                eventArray.push(event);
            });

            // Update the map with new markers using the eventArray
            renderMap(eventArray);

            // Store the events data globally so it can be accessed later
            window.eventsData = eventArray;
        })
        .catch(error => console.error('Error fetching events:', error));
}

// Zoom in function
function zoomIn() {
    currentZoom += 0.5;  // Increment zoom level by 0.5
    Plotly.relayout('map-container', {'mapbox.zoom': currentZoom});  // Apply zoom change
}

// Zoom out function
function zoomOut() {
    currentZoom -= 0.5;  // Decrement zoom level by 0.5
    Plotly.relayout('map-container', {'mapbox.zoom': currentZoom});  // Apply zoom change
}

function showEventOnMap() {
    const select = document.getElementById('event-select');
    const selectedIndex = select.value;  // Get the selected index
    const selectedEvent = window.eventsData[selectedIndex];  // Get the selected event object

    if (selectedEvent) {
        // Call renderMap() with the selected index to highlight the marker
        renderMap(window.eventsData, selectedIndex);

        // Display event information and weather data
        const weatherInfo = selectedEvent.weather
            ? `<b>Weather:</b> ${selectedEvent.weather}, Temp: ${selectedEvent.temperature}°C
               <img src="https://openweathermap.org/img/wn/${selectedEvent.weather.icon}.png" alt="Weather icon"><br>`
            : '<b>Weather:</b> Not available<br>';

        // Populate the information box
        const infoBox = document.getElementById('event-info-box');
        infoBox.innerHTML = `
            <b>Event:</b> ${selectedEvent.title}<br>
            <b>Date:</b> ${selectedEvent.date}<br>
            <b>Location:</b> <a href="${selectedEvent.url}" target="_blank">${selectedEvent.location}</a><br>
            ${weatherInfo}
        `;
    }
}

// Function to filter events based on the selected date from the calendar
function filterEventsByDate(selectedDate) {
    const filteredEvents = window.eventsData.filter(event => {
        // Parse the event date string to match the format (Y-m-d)
        const eventDate = new Date(event.date).toISOString().split('T')[0];  // Format 'YYYY-MM-DD'
        return eventDate === selectedDate;  // Return true if the event matches the selected date
    });

    // Update the dropdown with filtered events
    updateEventDropdown(filteredEvents);

    // Optionally, update the map to show only filtered events
    renderMap(filteredEvents);
}

// Function to update the event dropdown with filtered events
function updateEventDropdown(events) {
    const eventSelect = document.getElementById("event-select");
    eventSelect.innerHTML = "";  // Clear existing options

    events.forEach((event, index) => {
        const option = document.createElement("option");
        option.value = index;
        option.text = `Event: ${event.title}, Date: ${event.date}`;
        eventSelect.appendChild(option);
    });

    // Store the filtered events globally
    window.filteredEvents = events;
}

// Initialize the calendar (Flatpickr) for date selection
flatpickr("#date-picker", {
    dateFormat: "Y-m-d",  // Set the date format (adjust based on your needs)
    onChange: function(selectedDates, dateStr, instance) {
        console.log("Selected date: ", dateStr);
        // Call the function to filter events by the selected date
        filterEventsByDate(dateStr);
    }
});

// Call the renderMap function with empty data to load the map initially
renderMap();

// Call the fetchEvents function when the page loads
// fetchEvents();

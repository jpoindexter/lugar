#!/usr/bin/env node

import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from "@modelcontextprotocol/sdk/types.js";
import axios from "axios";

const NOMINATIM_BASE = "https://nominatim.openstreetmap.org";
const OSRM_BASE = "https://router.project-osrm.org";
const USER_AGENT = "Lugar-MCP-Server/1.0 (https://github.com/yourusername/lugar)";

// Rate limiting for Nominatim (1 req/sec)
let lastNominatimRequest = 0;
async function nominatimRateLimit() {
  const now = Date.now();
  const elapsed = now - lastNominatimRequest;
  if (elapsed < 1000) {
    await new Promise(resolve => setTimeout(resolve, 1000 - elapsed));
  }
  lastNominatimRequest = Date.now();
}

interface NominatimResult {
  lat: string;
  lon: string;
  display_name: string;
  address?: {
    suburb?: string;
    neighbourhood?: string;
    quarter?: string;
    city?: string;
    town?: string;
    municipality?: string;
    postcode?: string;
  };
}

interface OSRMRoute {
  distance: number;
  duration: number;
}

const server = new Server(
  {
    name: "openstreetmap-server",
    version: "0.1.0",
  },
  {
    capabilities: {
      tools: {},
    },
  }
);

server.setRequestHandler(ListToolsRequestSchema, async () => {
  return {
    tools: [
      {
        name: "osm_geocode_forward",
        description:
          "Convert an address to geographic coordinates using OpenStreetMap Nominatim. Free service, 1 request/second limit.",
        inputSchema: {
          type: "object",
          properties: {
            query: {
              type: "string",
              description: "The address to geocode (e.g., 'Carrer de Valencia 123, Barcelona')",
            },
          },
          required: ["query"],
        },
      },
      {
        name: "osm_geocode_reverse",
        description:
          "Convert coordinates to an address and neighborhood information using OpenStreetMap Nominatim.",
        inputSchema: {
          type: "object",
          properties: {
            latitude: {
              type: "number",
              description: "Latitude coordinate",
            },
            longitude: {
              type: "number",
              description: "Longitude coordinate",
            },
          },
          required: ["latitude", "longitude"],
        },
      },
      {
        name: "osm_calculate_distance",
        description:
          "Calculate walking/driving distance and duration between two locations using OSRM (Open Source Routing Machine). Returns distance in meters and duration in seconds.",
        inputSchema: {
          type: "object",
          properties: {
            origin_lat: {
              type: "number",
              description: "Origin latitude",
            },
            origin_lng: {
              type: "number",
              description: "Origin longitude",
            },
            destination_lat: {
              type: "number",
              description: "Destination latitude",
            },
            destination_lng: {
              type: "number",
              description: "Destination longitude",
            },
            mode: {
              type: "string",
              enum: ["foot", "car", "bike"],
              description: "Travel mode (default: foot)",
              default: "foot",
            },
          },
          required: ["origin_lat", "origin_lng", "destination_lat", "destination_lng"],
        },
      },
      {
        name: "osm_search_places",
        description:
          "Search for nearby places using Overpass API (OpenStreetMap's query service). Can find amenities like metro stations, parks, supermarkets, etc.",
        inputSchema: {
          type: "object",
          properties: {
            latitude: {
              type: "number",
              description: "Center point latitude",
            },
            longitude: {
              type: "number",
              description: "Center point longitude",
            },
            radius: {
              type: "number",
              description: "Search radius in meters (default: 500)",
              default: 500,
            },
            amenity_type: {
              type: "string",
              description: "OSM amenity type (e.g., 'subway', 'supermarket', 'park', 'restaurant')",
            },
          },
          required: ["latitude", "longitude"],
        },
      },
    ],
  };
});

server.setRequestHandler(CallToolRequestSchema, async (request) => {
  try {
    switch (request.params.name) {
      case "osm_geocode_forward": {
        const { query } = request.params.arguments as { query: string };

        await nominatimRateLimit();

        const response = await axios.get<NominatimResult[]>(`${NOMINATIM_BASE}/search`, {
          params: {
            q: query,
            format: "json",
            addressdetails: 1,
          },
          headers: {
            "User-Agent": USER_AGENT,
          },
        });

        if (!response.data || response.data.length === 0) {
          return {
            content: [
              {
                type: "text",
                text: `No results found for address: ${query}`,
              },
            ],
          };
        }

        const result = response.data[0];
        const addr = result.address || {};

        return {
          content: [
            {
              type: "text",
              text: JSON.stringify(
                {
                  address: result.display_name,
                  latitude: parseFloat(result.lat),
                  longitude: parseFloat(result.lon),
                  neighborhood: addr.suburb || addr.neighbourhood || addr.quarter,
                  city: addr.city || addr.town || addr.municipality,
                  postal_code: addr.postcode,
                },
                null,
                2
              ),
            },
          ],
        };
      }

      case "osm_geocode_reverse": {
        const { latitude, longitude } = request.params.arguments as {
          latitude: number;
          longitude: number;
        };

        await nominatimRateLimit();

        const response = await axios.get<NominatimResult>(`${NOMINATIM_BASE}/reverse`, {
          params: {
            lat: latitude,
            lon: longitude,
            format: "json",
            addressdetails: 1,
          },
          headers: {
            "User-Agent": USER_AGENT,
          },
        });

        if (!response.data) {
          return {
            content: [
              {
                type: "text",
                text: `No address found for coordinates: ${latitude}, ${longitude}`,
              },
            ],
          };
        }

        const result = response.data;
        const addr = result.address || {};

        return {
          content: [
            {
              type: "text",
              text: JSON.stringify(
                {
                  address: result.display_name,
                  neighborhood: addr.suburb || addr.neighbourhood || addr.quarter,
                  city: addr.city || addr.town || addr.municipality,
                  postal_code: addr.postcode,
                },
                null,
                2
              ),
            },
          ],
        };
      }

      case "osm_calculate_distance": {
        const { origin_lat, origin_lng, destination_lat, destination_lng, mode = "foot" } =
          request.params.arguments as {
            origin_lat: number;
            origin_lng: number;
            destination_lat: number;
            destination_lng: number;
            mode?: string;
          };

        // Map mode to OSRM profile
        const modeMap: { [key: string]: string } = {
          foot: "foot",
          walk: "foot",
          car: "car",
          drive: "car",
          bike: "bike",
          bicycle: "bike",
        };

        const profile = modeMap[mode.toLowerCase()] || "foot";

        const url = `${OSRM_BASE}/route/v1/${profile}/${origin_lng},${origin_lat};${destination_lng},${destination_lat}`;

        const response = await axios.get(url, {
          params: {
            overview: "false",
            steps: "false",
          },
        });

        if (response.data.code !== "Ok" || !response.data.routes || response.data.routes.length === 0) {
          return {
            content: [
              {
                type: "text",
                text: "No route found between these locations",
              },
            ],
          };
        }

        const route: OSRMRoute = response.data.routes[0];
        const distance = Math.round(route.distance);
        const duration = Math.round(route.duration);

        // Format text
        const distanceText = distance < 1000
          ? `${distance} m`
          : `${(distance / 1000).toFixed(1)} km`;

        const durationText = duration < 60
          ? `${duration} sec`
          : `${Math.floor(duration / 60)} min`;

        return {
          content: [
            {
              type: "text",
              text: JSON.stringify(
                {
                  mode,
                  distance_meters: distance,
                  distance_text: distanceText,
                  duration_seconds: duration,
                  duration_text: durationText,
                },
                null,
                2
              ),
            },
          ],
        };
      }

      case "osm_search_places": {
        const { latitude, longitude, radius = 500, amenity_type } = request.params
          .arguments as {
          latitude: number;
          longitude: number;
          radius?: number;
          amenity_type?: string;
        };

        // Build Overpass query
        const amenityFilter = amenity_type ? `["amenity"="${amenity_type}"]` : `["amenity"]`;
        const query = `
          [out:json][timeout:5];
          (
            node${amenityFilter}(around:${radius},${latitude},${longitude});
          );
          out body;
        `;

        const response = await axios.post(
          "https://overpass-api.de/api/interpreter",
          `data=${encodeURIComponent(query)}`,
          {
            headers: {
              "Content-Type": "application/x-www-form-urlencoded",
              "User-Agent": USER_AGENT,
            },
          }
        );

        const elements = response.data.elements || [];

        if (elements.length === 0) {
          return {
            content: [
              {
                type: "text",
                text: `No places found within ${radius}m`,
              },
            ],
          };
        }

        // Calculate distances and format results
        const places = elements.slice(0, 20).map((elem: any) => {
          const lat = elem.lat;
          const lon = elem.lon;

          // Simple distance calculation
          const dx = (lon - longitude) * Math.cos((latitude * Math.PI) / 180) * 111000;
          const dy = (lat - latitude) * 111000;
          const distance = Math.round(Math.sqrt(dx * dx + dy * dy));

          return {
            name: elem.tags?.name || "Unknown",
            amenity: elem.tags?.amenity || "unknown",
            distance_meters: distance,
            latitude: lat,
            longitude: lon,
          };
        });

        // Sort by distance
        places.sort((a, b) => a.distance_meters - b.distance_meters);

        return {
          content: [
            {
              type: "text",
              text: JSON.stringify(
                {
                  total: elements.length,
                  showing: places.length,
                  places,
                },
                null,
                2
              ),
            },
          ],
        };
      }

      default:
        throw new Error(`Unknown tool: ${request.params.name}`);
    }
  } catch (error: any) {
    return {
      content: [
        {
          type: "text",
          text: `Error: ${error.message}\n${error.response?.data ? JSON.stringify(error.response.data, null, 2) : ""}`,
        },
      ],
      isError: true,
    };
  }
});

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error("OpenStreetMap MCP server running on stdio");
}

main().catch((error) => {
  console.error("Fatal error in main():", error);
  process.exit(1);
});

#!/usr/bin/env node

import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from "@modelcontextprotocol/sdk/types.js";
import axios from "axios";

const RADAR_API_BASE = "https://api.radar.io/v1";
const RADAR_SECRET_KEY = process.env.RADAR_SECRET_KEY;

if (!RADAR_SECRET_KEY) {
  console.error("Error: RADAR_SECRET_KEY environment variable is required");
  process.exit(1);
}

const radarClient = axios.create({
  baseURL: RADAR_API_BASE,
  headers: {
    Authorization: RADAR_SECRET_KEY,
    "Content-Type": "application/json",
  },
});

interface RadarGeocodeResult {
  addresses: Array<{
    formattedAddress: string;
    latitude: number;
    longitude: number;
    neighborhood?: string;
    city?: string;
    postalCode?: string;
  }>;
}

interface RadarDistanceResult {
  routes: Array<{
    distance: { value: number; text: string };
    duration: { value: number; text: string };
  }>;
}

interface RadarPlacesResult {
  places: Array<{
    name: string;
    categories: string[];
    distance: number;
    location: {
      coordinates: [number, number]; // [lng, lat]
    };
  }>;
}

const server = new Server(
  {
    name: "radar-maps-server",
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
        name: "geocode_forward",
        description:
          "Convert an address to geographic coordinates (latitude, longitude). Useful for Barcelona apartment addresses.",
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
        name: "geocode_reverse",
        description:
          "Convert coordinates to an address and neighborhood information.",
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
        name: "calculate_distance",
        description:
          "Calculate walking/driving distance and duration between two locations. Returns distance in meters and duration in seconds.",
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
        name: "search_nearby_places",
        description:
          "Find nearby places like metro stations, parks, supermarkets within a radius. Returns up to 100 places.",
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
            categories: {
              type: "array",
              items: { type: "string" },
              description:
                "Filter by categories (e.g., ['public-transit', 'park', 'grocery'])",
            },
            chains: {
              type: "array",
              items: { type: "string" },
              description:
                "Filter by chain names (e.g., ['mercadona', 'carrefour'])",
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
      case "geocode_forward": {
        const { query } = request.params.arguments as { query: string };
        const response = await radarClient.get<RadarGeocodeResult>("/geocode/forward", {
          params: { query },
        });

        if (!response.data.addresses || response.data.addresses.length === 0) {
          return {
            content: [
              {
                type: "text",
                text: `No results found for address: ${query}`,
              },
            ],
          };
        }

        const address = response.data.addresses[0];
        return {
          content: [
            {
              type: "text",
              text: JSON.stringify(
                {
                  address: address.formattedAddress,
                  latitude: address.latitude,
                  longitude: address.longitude,
                  neighborhood: address.neighborhood,
                  city: address.city,
                  postalCode: address.postalCode,
                },
                null,
                2
              ),
            },
          ],
        };
      }

      case "geocode_reverse": {
        const { latitude, longitude } = request.params.arguments as {
          latitude: number;
          longitude: number;
        };
        const response = await radarClient.get<RadarGeocodeResult>("/geocode/reverse", {
          params: {
            coordinates: `${latitude},${longitude}`,
          },
        });

        if (!response.data.addresses || response.data.addresses.length === 0) {
          return {
            content: [
              {
                type: "text",
                text: `No address found for coordinates: ${latitude}, ${longitude}`,
              },
            ],
          };
        }

        const address = response.data.addresses[0];
        return {
          content: [
            {
              type: "text",
              text: JSON.stringify(
                {
                  address: address.formattedAddress,
                  neighborhood: address.neighborhood,
                  city: address.city,
                  postalCode: address.postalCode,
                },
                null,
                2
              ),
            },
          ],
        };
      }

      case "calculate_distance": {
        const { origin_lat, origin_lng, destination_lat, destination_lng, mode = "foot" } =
          request.params.arguments as {
            origin_lat: number;
            origin_lng: number;
            destination_lat: number;
            destination_lng: number;
            mode?: string;
          };

        const response = await radarClient.get<RadarDistanceResult>("/route/distance", {
          params: {
            origin: `${origin_lat},${origin_lng}`,
            destination: `${destination_lat},${destination_lng}`,
            modes: mode,
            units: "metric",
          },
        });

        if (!response.data.routes || response.data.routes.length === 0) {
          return {
            content: [
              {
                type: "text",
                text: "No route found between these locations",
              },
            ],
          };
        }

        const route = response.data.routes[0];
        return {
          content: [
            {
              type: "text",
              text: JSON.stringify(
                {
                  mode,
                  distance_meters: route.distance.value,
                  distance_text: route.distance.text,
                  duration_seconds: route.duration.value,
                  duration_text: route.duration.text,
                },
                null,
                2
              ),
            },
          ],
        };
      }

      case "search_nearby_places": {
        const { latitude, longitude, radius = 500, categories, chains } = request.params
          .arguments as {
          latitude: number;
          longitude: number;
          radius?: number;
          categories?: string[];
          chains?: string[];
        };

        const params: any = {
          near: `${latitude},${longitude}`,
          radius,
        };

        if (categories && categories.length > 0) {
          params.categories = categories.join(",");
        }

        if (chains && chains.length > 0) {
          params.chains = chains.join(",");
        }

        const response = await radarClient.get<RadarPlacesResult>("/search/places", {
          params,
        });

        if (!response.data.places || response.data.places.length === 0) {
          return {
            content: [
              {
                type: "text",
                text: `No places found within ${radius}m`,
              },
            ],
          };
        }

        const places = response.data.places.map((place) => ({
          name: place.name,
          categories: place.categories,
          distance_meters: Math.round(place.distance),
          latitude: place.location.coordinates[1],
          longitude: place.location.coordinates[0],
        }));

        return {
          content: [
            {
              type: "text",
              text: JSON.stringify(
                {
                  total: places.length,
                  places: places.slice(0, 20), // Return top 20 for readability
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
  console.error("Radar Maps MCP server running on stdio");
}

main().catch((error) => {
  console.error("Fatal error in main():", error);
  process.exit(1);
});

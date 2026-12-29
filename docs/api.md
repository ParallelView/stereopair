# API

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/api/predict` | Generate a scene, stereo image, depth comparison, or video job |
| GET | `/api/video-jobs/{id}` | Poll video or GIF progress |
| POST | `/api/video-jobs/{id}/stop` | Stop and save a partial result |
| GET | `/api/scenes/{id}/stereo` | Preview a recent stereo photo at another depth |
| POST | `/api/scenes/{id}/stereo` | Save a recent stereo photo at another depth or format |
| POST | `/api/files/{id}.mp4/swap-eyes` | Copy a stereo video or GIF with its eye views exchanged |
| POST | `/api/files/{name}/reddit` | Get a copy that fits Reddit: images under 20 MB, GIFs under 100 MB, MP4 unchanged |
| POST | `/api/live/frame` | Render one JPEG as live side-by-side stereo |
| GET | `/api/files/{id}.ply` | Download PLY file |
| GET | `/api/files/{id}.mp4` | Download video |
| GET | `/api/gpu/status` | GPU status |
| POST | `/api/gpu/offload` | Release GPU memory |
| GET | `/docs` | Swagger documentation |

### Example: Generate 3D Scene

```bash
# Upload image and generate 3D
curl -X POST http://localhost:8080/api/predict \
  -F "file=@photo.jpg" \
  -F "render_video=true"

# Response
{
  "task_id": "abc123",
  "ply_url": "/api/files/abc123.ply",
  "video_url": "/api/files/abc123.mp4"
}

# Download results
curl -O http://localhost:8080/api/files/abc123.ply
curl -O http://localhost:8080/api/files/abc123.mp4
```

### GPU Management

```bash
# Check GPU status
curl http://localhost:8080/api/gpu/status
# {"device":"cuda","model_loaded":true,"gpu_memory_allocated_mb":2694}

# Release GPU memory
curl -X POST http://localhost:8080/api/gpu/offload
# {"status":"offloaded"}
```

## MCP server

Stereopair includes an MCP (Model Context Protocol) server for AI assistant integration.

### Configuration

Add to your MCP client config (e.g., Claude Desktop):

```json
{
  "mcpServers": {
    "sharp": {
      "command": "docker",
      "args": ["exec", "-i", "sharp-service", "python", "mcp_server.py"]
    }
  }
}
```

On an Apple Silicon Mac, run `./start_mac.sh` once, then use the full path to this folder:

```json
{
  "mcpServers": {
    "sharp": {
      "command": "/path/to/stereopair/.venv/bin/python",
      "args": ["/path/to/stereopair/mcp_server.py"]
    }
  }
}
```

### Available Tools

| Tool | Description |
|------|-------------|
| `predict` | Generate 3D from single image |
| `batch_predict` | Process multiple images |
| `gpu_status` | Check GPU status |
| `gpu_offload` | Release GPU memory |
| `get_supported_formats` | List supported image formats |

### MCP Usage Example

```
User: Generate a 3D scene from /path/to/image.jpg

Assistant: I'll generate a 3D Gaussian Splat from that image.
[Calls predict tool with file_path="/path/to/image.jpg"]
Result: PLY file saved to /tmp/sharp/output/image.ply
```

More about the MCP server: [MCP guide](MCP_GUIDE.md).

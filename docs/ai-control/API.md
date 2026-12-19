# FaceFusion AI 控制接口

这份文档同时给人读，也给别的 AI 拉取。工具表每次从当前进程的 `tool_definitions()` 生成，和 MCP `tools/list` 是同一份。状态键很多，而且随本机 ffmpeg、推理后端变化，所以不在这里展开；用 `list_features` 和 `list_choices` 现查。

## 给其他 AI

FaceFusion 用 `--ai-http` 启动后，直接 GET，不要等人把文件贴进对话：

- `GET http://127.0.0.1:7861/api/docs`：JSON。字段 `markdown` 是本文，`tools` 是名称、说明和 `inputSchema`，另外有 `endpoints`、`resources`、`openapi`。
- `GET http://127.0.0.1:7861/api/ai-docs`：与 `/api/docs` 相同。
- `GET http://127.0.0.1:7861/api/docs.md`：原始 Markdown，响应头带 `Content-Disposition: attachment; filename="API.md"`。
- `GET /api/docs?format=markdown`，或请求头 `Accept: text/markdown`：只要 Markdown 正文。

主机和端口以实际启动参数为准。界面「关于」页会写出当前可复制的地址。设置了 `--ai-token` 时，加上 `Authorization: Bearer <token>`。

读完后用 `POST /api/call` 调工具。不要猜枚举值。`dry_run=true` 只检查素材和队列，不加载模型，也不做推理。

## 启动

界面和接口在同一个进程里，写入的状态就是界面下一次处理会读到的状态：

```text
python facefusion.py run --ai-http --ai-port 7861
```

只有接口、没有界面：

```text
python facefusion.py mcp --ai-http --ai-port 7861
```

stdio MCP 没有 HTTP 文档地址：

```text
python facefusion.py mcp
```

默认只绑定 `127.0.0.1`。`--ai-host` 改成其他地址时，同时设置 `--ai-token`，并且只放在可信网络里。

## HTTP

| 方法 | 路径 | 作用 |
| --- | --- | --- |
| GET | `/api/docs` | 接口文档 JSON，含 markdown、tools、endpoints。查询 format=markdown 时返回原文。 |
| GET | `/api/ai-docs` | 与 /api/docs 相同。 |
| GET | `/api/docs.md` | 原始 Markdown，下载文件名为 API.md。 |
| GET | `/health` | 存活检查。 |
| GET | `/api/status` | 语言、路径、处理器和进度。 |
| GET | `/api/state` | 状态。查询参数 keys 可重复；省略则返回全部。 |
| GET | `/api/features` | 功能目录。查询参数 priority 可选 P0、P1、P2。 |
| GET | `/api/jobs` | 任务列表。查询参数 status 可选。 |
| GET | `/api/choices` | 某个状态键的合法值。查询参数 key 必填。 |
| GET | `/mcp/sse` | SSE。首个事件是 endpoint，数据为 /mcp，之后心跳。 |
| POST | `/mcp` | 一条 MCP JSON-RPC。方法有 initialize、ping、tools/list、tools/call、resources/list、resources/read。 |
| POST | `/api/call` | 调用一个工具。正文是 {"name","arguments"}。 |

## 调用

快捷方式，成功时 `ok` 为 true，结果在 `result`：

```json
POST /api/call
{"name":"get_status","arguments":{}}
```

同一条调用写成 MCP JSON-RPC，发到 `POST /mcp`：

```json
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_status","arguments":{}}}
```

stdio 是一行一个 JSON-RPC，日志只写 stderr。

先 `list_features` 看有哪些键，再 `list_choices` 看某个键允许的值，然后 `set_option` 或下表里的快捷工具写入。确认素材和模型就绪后，再把 `dry_run` 设为 false。

约束：

- `delete_jobs` 必须 `confirm=true`。
- `quit` 默认只停 AI 接口。`terminate_app=true` 才退出整个 FaceFusion。
- `download_models` 在 `execute=false` 时不访问网络。
- 写入会同时更新 cli 和 ui 两份状态。已经打开的 Gradio 控件不会因此自己改外观。
- 独立的 `mcp` 进程不能遥控另一个已经打开的界面进程。要控制正在看的界面，用那个界面进程上的 `--ai-http`。

## 工具

共 39 个。下面的说明和 inputSchema 来自当前进程，调用时把对象作为 `arguments`。

### get_status

读取语言、路径、处理器、下载进度和进程状态。

```json
{
  "type": "object",
  "properties": {}
}
```

### get_state

读取全部或指定状态键。

```json
{
  "type": "object",
  "properties": {
    "keys": {
      "type": "array",
      "items": {
        "type": "string"
      }
    }
  }
}
```

### list_features

列出可控制功能。priority 可选 P0、P1、P2。

```json
{
  "type": "object",
  "properties": {
    "priority": {
      "type": "string"
    }
  }
}
```

### list_choices

列出某个状态键当前允许的取值。

```json
{
  "type": "object",
  "required": [
    "key"
  ],
  "properties": {
    "key": {
      "type": "string"
    }
  }
}
```

### set_option

校验并写入一个状态键或会话键。

```json
{
  "type": "object",
  "required": [
    "key",
    "value"
  ],
  "properties": {
    "key": {
      "type": "string"
    }
  }
}
```

### set_options

按对象顺序写入多个键。

```json
{
  "type": "object",
  "required": [
    "values"
  ],
  "properties": {
    "values": {
      "type": "object"
    }
  }
}
```

### set_language

设置语言。persist=true 才写入 ini，且不重启界面。

```json
{
  "type": "object",
  "required": [
    "language"
  ],
  "properties": {
    "language": {
      "type": "string"
    },
    "persist": {
      "type": "boolean"
    }
  }
}
```

### set_theme

设置 dark 或 light。persist=true 才写入 ini。

```json
{
  "type": "object",
  "required": [
    "theme"
  ],
  "properties": {
    "theme": {
      "type": "string"
    },
    "persist": {
      "type": "boolean"
    }
  }
}
```

### set_processors

设置处理器列表。

```json
{
  "type": "object",
  "required": [
    "processors"
  ],
  "properties": {
    "processors": {
      "type": "array",
      "items": {
        "type": "string"
      }
    }
  }
}
```

### set_source

设置源文件列表。

```json
{
  "type": "object",
  "required": [
    "paths"
  ],
  "properties": {
    "paths": {
      "type": "array",
      "items": {
        "type": "string"
      }
    }
  }
}
```

### set_target

设置目标文件。

```json
{
  "type": "object",
  "required": [
    "path"
  ],
  "properties": {
    "path": {
      "type": "string"
    }
  }
}
```

### set_output

设置输出路径。

```json
{
  "type": "object",
  "required": [
    "path"
  ],
  "properties": {
    "path": {
      "type": "string"
    }
  }
}
```

### set_face_swapper_model

设置换脸模型，并可同时设置像素提升和权重。

```json
{
  "type": "object",
  "required": [
    "model"
  ],
  "properties": {
    "model": {
      "type": "string"
    },
    "pixel_boost": {
      "type": "string"
    },
    "weight": {
      "type": "number"
    }
  }
}
```

### set_ui

设置界面工作流、预览和摄像头会话项。

```json
{
  "type": "object",
  "properties": {
    "ui_workflow": {},
    "ui_layouts": {},
    "open_browser": {},
    "preview_mode": {},
    "preview_resolution": {},
    "preview_frame": {},
    "ui_view": {},
    "show_guide": {},
    "webcam_mode": {},
    "webcam_resolution": {},
    "webcam_fps": {},
    "webcam_device_id": {}
  }
}
```

### set_execution

设置推理后端、线程、显存策略和日志级别。

```json
{
  "type": "object",
  "properties": {
    "execution_providers": {},
    "execution_device_ids": {},
    "execution_thread_count": {},
    "video_memory_strategy": {},
    "log_level": {}
  }
}
```

### set_batch_patterns

设置批量通配。

```json
{
  "type": "object",
  "properties": {
    "source_pattern": {
      "type": "string"
    },
    "target_pattern": {
      "type": "string"
    },
    "output_pattern": {
      "type": "string"
    }
  }
}
```

### plan_preview

检查素材并返回将使用的工作流，不渲染预览。

```json
{
  "type": "object",
  "properties": {}
}
```

### plan_batch

展开批量通配，不创建任务。

```json
{
  "type": "object",
  "properties": {}
}
```

### run_instant

按当前状态做即时处理。dry_run=true 只返回计划。

```json
{
  "type": "object",
  "properties": {
    "dry_run": {
      "type": "boolean"
    }
  }
}
```

### run_batch

按通配批量处理。dry_run=true 只返回计划。

```json
{
  "type": "object",
  "properties": {
    "dry_run": {
      "type": "boolean"
    }
  }
}
```

### stop_processing

请求停止当前处理。

```json
{
  "type": "object",
  "properties": {}
}
```

### clear_temp

清理当前目标的临时帧目录。

```json
{
  "type": "object",
  "properties": {}
}
```

### list_jobs

按状态列出任务。省略 status 时返回全部。

```json
{
  "type": "object",
  "properties": {
    "status": {
      "type": "string"
    }
  }
}
```

### create_job

创建草稿任务。

```json
{
  "type": "object",
  "required": [
    "job_id"
  ],
  "properties": {
    "job_id": {
      "type": "string"
    }
  }
}
```

### add_job_step

把当前状态追加为草稿步骤，可用 values 先改状态。

```json
{
  "type": "object",
  "required": [
    "job_id"
  ],
  "properties": {
    "job_id": {
      "type": "string"
    },
    "values": {
      "type": "object"
    }
  }
}
```

### remix_job_step

基于已有步骤追加 remix。

```json
{
  "type": "object",
  "required": [
    "job_id",
    "step_index"
  ],
  "properties": {
    "job_id": {
      "type": "string"
    },
    "step_index": {
      "type": "integer"
    },
    "values": {
      "type": "object"
    }
  }
}
```

### insert_job_step

在指定位置插入步骤。

```json
{
  "type": "object",
  "required": [
    "job_id",
    "step_index"
  ],
  "properties": {
    "job_id": {
      "type": "string"
    },
    "step_index": {
      "type": "integer"
    },
    "values": {
      "type": "object"
    }
  }
}
```

### remove_job_step

删除草稿中的步骤。

```json
{
  "type": "object",
  "required": [
    "job_id",
    "step_index"
  ],
  "properties": {
    "job_id": {
      "type": "string"
    },
    "step_index": {
      "type": "integer"
    }
  }
}
```

### submit_job

提交草稿任务到队列。

```json
{
  "type": "object",
  "required": [
    "job_id"
  ],
  "properties": {
    "job_id": {
      "type": "string"
    }
  }
}
```

### submit_jobs

提交全部草稿。

```json
{
  "type": "object",
  "properties": {
    "halt_on_error": {
      "type": "boolean"
    }
  }
}
```

### delete_job

删除一个任务。

```json
{
  "type": "object",
  "required": [
    "job_id"
  ],
  "properties": {
    "job_id": {
      "type": "string"
    }
  }
}
```

### delete_jobs

删除全部任务。必须 confirm=true。

```json
{
  "type": "object",
  "properties": {
    "halt_on_error": {
      "type": "boolean"
    },
    "confirm": {
      "type": "boolean"
    }
  }
}
```

### run_job

运行已排队任务。dry_run=true 不执行推理。

```json
{
  "type": "object",
  "required": [
    "job_id"
  ],
  "properties": {
    "job_id": {
      "type": "string"
    },
    "dry_run": {
      "type": "boolean"
    }
  }
}
```

### run_jobs

运行全部排队任务。dry_run=true 只报告队列。

```json
{
  "type": "object",
  "properties": {
    "dry_run": {
      "type": "boolean"
    },
    "halt_on_error": {
      "type": "boolean"
    }
  }
}
```

### retry_job

重试失败任务。dry_run=true 不改状态。

```json
{
  "type": "object",
  "required": [
    "job_id"
  ],
  "properties": {
    "job_id": {
      "type": "string"
    },
    "dry_run": {
      "type": "boolean"
    }
  }
}
```

### retry_jobs

重试全部失败任务。dry_run=true 只报告。

```json
{
  "type": "object",
  "properties": {
    "dry_run": {
      "type": "boolean"
    },
    "halt_on_error": {
      "type": "boolean"
    }
  }
}
```

### download_models

设置下载范围。execute=false 时不下载。

```json
{
  "type": "object",
  "properties": {
    "download_scope": {
      "type": "string"
    },
    "download_providers": {
      "type": "array",
      "items": {
        "type": "string"
      }
    },
    "execute": {
      "type": "boolean"
    }
  }
}
```

### get_download_status

读取下载进度。

```json
{
  "type": "object",
  "properties": {}
}
```

### quit

停止 AI 接口。terminate_app=true 才会退出整个程序。

```json
{
  "type": "object",
  "properties": {
    "terminate_app": {
      "type": "boolean"
    }
  }
}
```

## 资源

用 MCP `resources/read` 读取，`uri` 如下。

- `facefusion://status`：语言、路径、处理器和进度。
- `facefusion://state`：功能目录里每个键的当前值。
- `facefusion://features`：可控制功能：键、类型、合法值和优先级。
- `facefusion://jobs`：drafted、queued、completed、failed 中的任务。

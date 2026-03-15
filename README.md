# Mini-K8s 🦐

> 一个只有 ~300 行代码的最小化容器编排平台

![Python](https://img.shields.io/badge/Python-3.12+-blue)
![License](https://img.shields.io/badge/License-MIT-green)

## 特性

- 🚀 **一键部署** - RESTful API 部署容器服务
- 💓 **健康检查** - 自动检测并重启失败的容器
- 📝 **服务发现** - 内置服务注册与发现
- ⚖️ **扩缩容** - 支持增加/减少副本数
- 🐳 **Docker 集成** - 直接使用 Docker 运行

## 快速开始

### 安装依赖

```bash
# 克隆项目
git clone https://github.com/kuuila/mini-k8s.git
cd mini-k8s

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install docker flask
```

### 启动

```bash
python main.py
```

服务启动在 `http://localhost:8080`

## API 使用

### 部署服务

```bash
curl -X POST http://localhost:8080/deploy \
  -H "Content-Type: application/json" \
  -d '{
    "name": "nginx",
    "image": "nginx:latest",
    "ports": {"80": 8081},
    "replicas": 2
  }'
```

### 列出服务

```bash
curl http://localhost:8080/services
```

### 获取服务详情

```bash
curl http://localhost:8080/service/nginx
```

### 扩缩容

```bash
curl -X POST http://localhost:8080/scale \
  -H "Content-Type: application/json" \
  -d '{"name": "nginx", "replicas": 3}'
```

### 删除服务

```bash
curl -X DELETE "http://localhost:8080/delete?name=nginx"
```

### 列出所有容器

```bash
curl http://localhost:8080/containers
```

## 人话版原理

想象你在经营一家餐厅：

| 概念 | 餐厅比喻 |
|------|----------|
| 部署(deploy) | 雇一个新厨师 |
| 副本(replicas) | 几个厨师同时上班 |
| 健康检查(watcher) | 巡检厨师状态，晕倒立刻换人 |
| 服务发现(registry) | 顾客找服务员，服务员知道哪个厨师有空 |
| 扩缩容(scale) | 生意好就多雇人，生意差就裁员 |

## 项目结构

```
mini-k8s/
├── main.py      # 入口 + HTTP API
├── deploy.py    # 容器部署
├── watcher.py   # 健康检查
├── registry.py  # 服务发现
└── README.md
```

## 适用场景

- ✅ 学习容器编排原理
- ✅ 本地开发测试
- ✅ 小规模部署（< 10 个服务）
- ❌ 大规模生产环境（用 K8s）

## 对比 K8s

| 特性 | K8s | Mini-K8s |
|------|-----|----------|
| 代码量 | 百万行 | 300行 |
| 部署 | 复杂 | 简单 |
| 生态 | 丰富 | 基础 |
| 适合 | 生产 | 学习/玩具 |

## License

MIT © kuuila
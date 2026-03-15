#!/usr/bin/env python3
"""
Mini-K8s - 最小化容器编排平台
一个只有 200 行代码的 K8s 精简版
"""
import os
import sys
import json
import uuid
import threading
import time
from flask import Flask, request, jsonify
import docker
from deploy import Deployer
from watcher import HealthWatcher
from registry import ServiceRegistry

app = Flask(__name__)
client = docker.from_env()

# 全局组件
deployer = Deployer(client)
registry = ServiceRegistry()
watcher = HealthWatcher(client, registry, deployer)

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'})

@app.route('/deploy', methods=['POST'])
def deploy():
    """部署服务"""
    spec = request.json
    try:
        result = deployer.deploy(
            name=spec.get('name'),
            image=spec.get('image'),
            env=spec.get('env', {}),
            ports=spec.get('ports', {}),
            replicas=spec.get('replicas', 1)
        )
        # 注册服务
        for container in result:
            registry.register(spec['name'], container.id, container.attrs['NetworkSettings']['IPAddress'])
        return jsonify({'status': 'ok', 'containers': [c.id for c in result]})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 400

@app.route('/services', methods=['GET'])
def list_services():
    """列出所有服务"""
    return jsonify(registry.list_services())

@app.route('/service/<name>', methods=['GET'])
def get_service(name):
    """获取服务详情"""
    service = registry.get_service(name)
    if service:
        return jsonify(service)
    return jsonify({'error': 'service not found'}), 404

@app.route('/scale', methods=['POST'])
def scale():
    """扩缩容"""
    spec = request.json
    name = spec.get('name')
    replicas = spec.get('replicas', 1)
    try:
        result = deployer.scale(name, replicas)
        return jsonify({'status': 'ok', 'replicas': len(result)})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 400

@app.route('/delete', methods=['DELETE'])
def delete():
    """删除服务"""
    name = request.args.get('name')
    try:
        deployer.delete(name)
        registry.unregister(name)
        return jsonify({'status': 'ok'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 400

@app.route('/containers', methods=['GET'])
def list_containers():
    """列出所有容器"""
    containers = client.containers.list(all=True)
    return jsonify([{
        'id': c.id[:12],
        'name': c.name,
        'image': c.image.tags[0] if c.image.tags else c.image.short_id,
        'status': c.status,
        'created': c.attrs.get('Created', '')
    } for c in containers])

def main():
    port = int(os.environ.get('PORT', 8080))
    print(f"🚀 Mini-K8s starting on port {port}...")
    
    # 启动健康检查线程
    watcher_thread = threading.Thread(target=watcher.run, daemon=True)
    watcher_thread.start()
    
    app.run(host='0.0.0.0', port=port, debug=False)

if __name__ == '__main__':
    main()
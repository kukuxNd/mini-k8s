"""
健康检查模块 - 定期检查容器状态，挂了自动重启
"""
import time

class HealthWatcher:
    def __init__(self, client, registry, deployer, interval=10):
        self.client = client
        self.registry = registry
        self.deployer = deployer
        self.interval = interval
        self.label = 'mini-k8s'
    
    def run(self):
        """主循环"""
        print(f"💓 Health watcher started (interval: {self.interval}s)")
        while True:
            try:
                self.check_all()
            except Exception as e:
                print(f"Watcher error: {e}")
            time.sleep(self.interval)
    
    def check_all(self):
        """检查所有 mini-k8s 管理的容器"""
        containers = self.client.containers.list(all=True)
        for container in containers:
            if container.labels.get(self.label):
                self._check_container(container)
    
    def _check_container(self, container):
        """检查单个容器"""
        status = container.status
        
        # 运行中 - 检查健康状态
        if status == 'running':
            # 检查是否有健康检查
            health = container.attrs.get('State', {}).get('Health', {})
            if health:
                # Docker 自带健康检查
                health_status = health.get('Status', 'none')
                if health_status == 'unhealthy':
                    print(f"⚠️  Container {container.name} unhealthy, restarting...")
                    self._restart(container)
        elif status == 'exited':
            # 退出了 - 重启
            print(f"⚠️  Container {container.name} exited, restarting...")
            self._restart(container)
        elif status == 'dead':
            # 死了 - 删掉重建
            print(f"💀 Container {container.name} dead, recreating...")
            self._recreate(container)
    
    def _restart(self, container):
        """重启容器"""
        try:
            container.restart(timeout=10)
            print(f"🔄 Restarted {container.name}")
        except Exception as e:
            print(f"Failed to restart {container.name}: {e}")
            self._recreate(container)
    
    def _recreate(self, container):
        """重建容器（从第一个副本复制配置）"""
        try:
            name = container.labels.get(self.label)
            if not name:
                return
            
            # 找到同类容器
            siblings = self.deployer.get_service_containers(name)
            if not siblings:
                return
            
            # 用第一个作为模板
            template = siblings[0]
            image = template.image.tags[0] if template.image.tags else template.image.short_id
            env = template.attrs['Config']['Env']
            ports = {}
            for container_port, host_bindings in (template.attrs['NetworkSettings']['Ports'] or {}).items():
                if host_bindings:
                    ports[container_port] = int(host_bindings[0]['HostPort'])
            
            # 删除死的
            container.remove(force=True)
            
            # 创建新的
            new_container = self.client.containers.run(
                image=image,
                name=container.name,
                detach=True,
                environment=env,
                ports=ports if ports else None,
                labels={self.label: name},
            )
            print(f"♻️  Recreated {new_container.name} ({new_container.short_id})")
        except Exception as e:
            print(f"Failed to recreate: {e}")
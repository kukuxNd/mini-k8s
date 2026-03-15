"""
部署模块 - 负责容器生命周期管理
"""
import docker

class Deployer:
    def __init__(self, client: docker.DockerClient):
        self.client = client
        self.label = 'mini-k8s'
    
    def deploy(self, name, image, env=None, ports=None, replicas=1):
        """部署一个服务（多个副本）"""
        containers = []
        for i in range(replicas):
            container_name = f"{name}-{i}"
            containers.append(self._create_container(
                name=container_name,
                image=image,
                env=env or {},
                ports=ports or {}
            ))
        return containers
    
    def _create_container(self, name, image, env, ports):
        """创建单个容器"""
        # 清理旧容器
        self._cleanup(name)
        
        # 端口映射转换
        port_bindings = {}
        if ports:
            for container_port, host_port in ports.items():
                if isinstance(host_port, int):
                    port_bindings[f'{container_port}/tcp'] = host_port
        
        container = self.client.containers.run(
            image=image,
            name=name,
            detach=True,
            environment=env,
            ports=port_bindings if port_bindings else None,
            labels={self.label: name},
            remove=False
        )
        print(f"✅ Created container {name} ({container.short_id})")
        return container
    
    def _cleanup(self, name_prefix):
        """清理同名容器"""
        try:
            for c in self.client.containers.list(all=True):
                if c.name.startswith(name_prefix) or c.labels.get(self.label) == name_prefix:
                    print(f"🗑️  Removing old container {c.name}")
                    c.stop(timeout=5)
                    c.remove()
        except Exception as e:
            print(f"Cleanup warning: {e}")
    
    def scale(self, name, replicas):
        """扩缩容"""
        # 找现有容器
        existing = []
        for c in self.client.containers.list(all=True):
            if c.name.startswith(f"{name}-") and c.labels.get(self.label) == name:
                existing.append(c)
        
        # 差异
        current = len(existing)
        if replicas > current:
            # 扩容 - 从第一个容器复制配置
            if existing:
                spec = existing[0]
                image = spec.image.tags[0] if spec.image.tags else spec.image.short_id
                env = spec.attrs['Config']['Env']
                ports = {}
                for container_port, host_bindings in (spec.attrs['NetworkSettings']['Ports'] or {}).items():
                    if host_bindings:
                        ports[container_port] = int(host_bindings[0]['HostPort'])
                new_containers = []
                for i in range(replicas - current):
                    new_containers.append(self._create_container(
                        name=f"{name}-{current + i}",
                        image=image,
                        env=self._parse_env(env),
                        ports=ports
                    ))
                return existing + new_containers
            else:
                raise Exception(f"No existing containers for {name}")
        elif replicas < current:
            # 缩容
            to_remove = existing[replicas:]
            for c in to_remove:
                c.stop(timeout=5)
                c.remove()
            return existing[:replicas]
        return existing
    
    def _parse_env(self, env_list):
        """解析环境变量列表为字典"""
        result = {}
        for item in env_list:
            if '=' in item:
                key, val = item.split('=', 1)
                result[key] = val
        return result
    
    def delete(self, name):
        """删除服务"""
        self._cleanup(name)
        print(f"🗑️  Deleted service {name}")
    
    def get_service_containers(self, name):
        """获取服务的所有容器"""
        containers = []
        for c in self.client.containers.list(all=True):
            if c.labels.get(self.label) == name:
                containers.append(c)
        return containers
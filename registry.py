"""
服务发现模块 - 简单的内存服务注册表
"""
import threading

class ServiceRegistry:
    """线程安全的服务注册表"""
    
    def __init__(self):
        self._lock = threading.RLock()
        self._services = {}  # {name: {container_id: ip}}
    
    def register(self, name, container_id, ip):
        """注册服务实例"""
        with self._lock:
            if name not in self._services:
                self._services[name] = {}
            self._services[name][container_id] = ip
            print(f"📝 Registered {name}:{container_id} -> {ip}")
    
    def unregister(self, name):
        """注销服务"""
        with self._lock:
            if name in self._services:
                del self._services[name]
                print(f"📝 Unregistered {name}")
    
    def unregister_instance(self, name, container_id):
        """注销单个实例"""
        with self._lock:
            if name in self._services and container_id in self._services[name]:
                del self._services[name][container_id]
    
    def get_service(self, name):
        """获取服务信息"""
        with self._lock:
            if name not in self._services:
                return None
            instances = []
            for container_id, ip in self._services[name].items():
                instances.append({
                    'container_id': container_id[:12],
                    'ip': ip
                })
            return {
                'name': name,
                'instances': instances,
                'count': len(instances)
            }
    
    def list_services(self):
        """列出所有服务"""
        with self._lock:
            return [
                {'name': name, 'count': len(instances)}
                for name, instances in self._services.items()
            ]
    
    def resolve(self, name):
        """解析服务为 IP 列表（用于负载均衡）"""
        with self._lock:
            if name not in self._services:
                return []
            return list(self._services[name].values())
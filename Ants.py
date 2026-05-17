import pygame
import random
import math
from collections import deque


WIDTH, HEIGHT = 1250, 750
FPS = 60

BG_COLOR = (12, 16, 26)
PANEL_COLOR = (20, 28, 42)
NODE_ACTIVE = (0, 255, 150)
NODE_FAILED = (255, 50, 50)
NODE_COMPROMISED = (255, 150, 0)
TEXT_COLOR = (200, 220, 255)
ANT_SECURE = (0, 200, 255)
ANT_UNSECURE = (255, 200, 50)

class Slider:
    def __init__(self, x, y, w, h, min_val, max_val, start_val, label):
        self.rect = pygame.Rect(x, y, w, h)
        self.min_val, self.max_val, self.val = min_val, max_val, start_val
        self.label, self.dragging = label, False

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and self.rect.collidepoint(event.pos):
            self.dragging = True
            return True
        elif event.type == pygame.MOUSEBUTTONUP: self.dragging = False
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            mouse_x = max(self.rect.left, min(event.pos[0], self.rect.right))
            new_val = int(self.min_val + ((mouse_x - self.rect.left) / self.rect.width) * (self.max_val - self.min_val))
            if new_val != self.val:
                self.val = new_val
                return True
        return False

    def draw(self, surface, font):
        pygame.draw.rect(surface, (50, 60, 80), self.rect, border_radius=5)
        fill_w = int(((self.val - self.min_val) / (self.max_val - self.min_val)) * self.rect.width)
        pygame.draw.rect(surface, NODE_ACTIVE, pygame.Rect(self.rect.x, self.rect.y, fill_w, self.rect.height), border_radius=5)
        pygame.draw.circle(surface, (255, 255, 255), (self.rect.x + fill_w, self.rect.centery), self.rect.height // 2 + 2)
        surface.blit(font.render(f"{self.label}: {self.val}", True, TEXT_COLOR), (self.rect.x, self.rect.y - 25))

class EdgeNetwork:
    def __init__(self):
        self.nodes, self.edges, self.lookup_edges = {}, {}, {}
        self.node_names = "ABCDEFGHIJKLMNOPQRST"
        self.build_network(20)

    def build_network(self, num_nodes):
        self.nodes.clear(); self.edges.clear(); self.lookup_edges.clear()
        
 
        for i in range(num_nodes):
            name = self.node_names[i]
            if i == 0: x, y = 80, HEIGHT // 2
            elif i == num_nodes - 1: x, y = WIDTH - 280 - 80, HEIGHT // 2
            else:
                col, row = (i - 1) % 5, (i - 1) // 5
                x, y = 220 + col * 140 + (70 if row % 2 != 0 else 0), 120 + row * 150
            self.nodes[name] = {'pos': (x, y), 'state': 'active', 'breach_count': 0}

       
        max_connections = min(4, num_nodes - 1) 
        
        for u in self.nodes:
            distances = []
            for v in self.nodes:
                if u != v:
                    dist = math.hypot(self.nodes[v]['pos'][0] - self.nodes[u]['pos'][0], self.nodes[v]['pos'][1] - self.nodes[u]['pos'][1])
                    distances.append((dist, v))
            
            
            distances.sort()
            
         
            for i in range(max_connections):
                v = distances[i][1]
                dist = distances[i][0]
                if (u, v) not in self.edges and (v, u) not in self.edges:
                    self.edges[(u, v)] = {'weight': max(1, int(dist / 30)), 'phero': 0.1, 'traffic': 0.0}

    
        for (u, v), data in self.edges.items():
            self.lookup_edges[(u, v)] = self.lookup_edges[(v, u)] = data

    def get_neighbors(self, node):
        return [n for n in self.nodes if (node, n) in self.lookup_edges and self.nodes[n]['state'] != 'failed']

    def find_route(self, start, end):
        current, path = start, [start]
        while current != end and len(path) < 25:
            valid_nodes = [n for n in self.get_neighbors(current) if n not in path]
            if not valid_nodes: return None
            
            probs = []
            for n in valid_nodes:
                edge = self.lookup_edges[(current, n)]
                effective_weight = edge['weight'] + edge['traffic']
                probs.append((edge['phero'] ** 1.0) * ((1.0 / effective_weight) ** 2.5))
                
            if sum(probs) == 0: return None
            current = random.choices(valid_nodes, weights=[p/sum(probs) for p in probs])[0]
            path.append(current)
        return path if current == end else None

    def evaporate(self):
        for data in self.edges.values():
            data['phero'] = max(0.05, data['phero'] * 0.99)
            data['traffic'] = max(0.0, data['traffic'] * 0.95)

    def deposit(self, path):
        if not path: return
        dist = sum([self.lookup_edges[(path[i], path[i+1])]['weight'] for i in range(len(path)-1)])
        for i in range(len(path)-1):
            edge = self.lookup_edges[(path[i], path[i+1])]
            edge['phero'] += (15.0 / dist)
            edge['traffic'] += 1.5

class Ant:
    def __init__(self, path, network, is_encrypted):
        self.path, self.network, self.is_encrypted = path, network, is_encrypted
        self.leg, self.progress, self.speed, self.compromised = 0, 0.0, 0.04, False

    def move(self):
        self.progress += self.speed
        if self.progress >= 1.0:
            self.progress, self.leg = 0.0, self.leg + 1
            current_node = self.path[self.leg]
            if self.network.nodes[current_node]['state'] == 'compromised' and not self.is_encrypted:
                self.compromised = True
                self.network.nodes[current_node]['breach_count'] += 1
        return self.leg >= len(self.path) - 1

    def get_pos(self):
        if self.leg >= len(self.path) - 1: return self.network.nodes[self.path[-1]]['pos']
        x1, y1 = self.network.nodes[self.path[self.leg]]['pos']
        x2, y2 = self.network.nodes[self.path[self.leg+1]]['pos']
        return (int(x1 + (x2 - x1) * self.progress), int(y1 + (y2 - y1) * self.progress))

def draw_glowing_line(surface, color, start, end, thickness):
    pygame.draw.line(surface, (color[0]//4, color[1]//4, color[2]//4), start, end, thickness + 8)
    pygame.draw.line(surface, color, start, end, thickness)

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Enterprise Edge Network: Clean KNN Mesh")
    clock = pygame.time.Clock()
    font_large, font_small = pygame.font.SysFont("consolas", 20, bold=True), pygame.font.SysFont("consolas", 14)
    
    net = EdgeNetwork()
    ants = []
    node_slider = Slider(WIDTH - 260, HEIGHT - 70, 220, 12, 3, 20, 20, "Active Nodes")
    
    metrics = {"sent": 0, "delivered": 0, "breached": 0, "swarm_mode": False, "encryption": False, "ids_active": False}
    success_history = deque([100.0] * 50, maxlen=50)
    selected_node = None 

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT: running = False
            
            if node_slider.handle_event(event):
                net.build_network(node_slider.val)
                ants.clear()
                metrics.update({"sent": 0, "delivered": 0, "breached": 0})
                success_history = deque([100.0] * 50, maxlen=50)
                selected_node = None
            
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mouse_pos = event.pos
                clicked_a_node = False
                for name, data in net.nodes.items():
                    nx, ny = data['pos']
                    if math.hypot(mouse_pos[0] - nx, mouse_pos[1] - ny) < 25:
                        selected_node = name if selected_node != name else None
                        clicked_a_node = True
                        break
                if not clicked_a_node and not node_slider.rect.collidepoint(mouse_pos):
                    selected_node = None
                
            elif event.type == pygame.KEYDOWN:
                end_node = list(net.nodes.keys())[-1]
                if event.key == pygame.K_SPACE:
                    route = net.find_route('A', end_node)
                    if route: ants.append(Ant(route, net, metrics['encryption'])); metrics["sent"] += 1
                elif event.key == pygame.K_s: metrics['swarm_mode'] = not metrics['swarm_mode']
                elif event.key == pygame.K_e: metrics['encryption'] = not metrics['encryption']
                elif event.key == pygame.K_i: metrics['ids_active'] = not metrics['ids_active']
                
                elif event.key == pygame.K_1 and selected_node:
                    current_state = net.nodes[selected_node]['state']
                    net.nodes[selected_node]['state'] = 'failed' if current_state != 'failed' else 'active'
                elif event.key == pygame.K_2 and selected_node:
                    current_state = net.nodes[selected_node]['state']
                    net.nodes[selected_node]['state'] = 'compromised' if current_state != 'compromised' else 'active'

        net.evaporate()
        
        if metrics['ids_active']:
            for name, data in net.nodes.items():
                if data['state'] == 'compromised' and data['breach_count'] > 5:
                    data['state'] = 'failed'

        end_node = list(net.nodes.keys())[-1]
        if metrics['swarm_mode'] and random.random() < 0.4: 
            route = net.find_route('A', end_node)
            if route: ants.append(Ant(route, net, metrics['encryption'])); metrics["sent"] += 1

        for ant in ants[:]:
            if ant.move():
                net.deposit(ant.path)
                metrics["delivered"] += 1
                if ant.compromised: metrics["breached"] += 1
                ants.remove(ant)

        success_rate = (metrics["delivered"] / metrics["sent"] * 100) if metrics["sent"] > 0 else 100
        if pygame.time.get_ticks() % 10 == 0: success_history.append(success_rate)

        screen.fill(BG_COLOR)

   
        for (u, v), data in net.edges.items():
      
            if data['phero'] <= 0.051 and data['traffic'] < 0.1:
                pygame.draw.line(screen, (25, 30, 45), net.nodes[u]['pos'], net.nodes[v]['pos'], 1)
            else:
                intensity = min(255, max(30, int(data['phero'] * 60)))
                thickness = min(12, max(1, int(data['phero'] * 2)))
                glow_color = (min(255, int(data['traffic']*30) + 40), intensity, max(40, 140 - int(data['traffic']*20)))
                draw_glowing_line(screen, glow_color, net.nodes[u]['pos'], net.nodes[v]['pos'], thickness)

     
        for name, data in net.nodes.items():
            color = NODE_ACTIVE if data['state'] == 'active' else NODE_FAILED if data['state'] == 'failed' else NODE_COMPROMISED
            size = 22 if name in ['A', end_node] else 16
            
            if selected_node == name:
                pulse = math.sin(pygame.time.get_ticks() / 150) * 3
                pygame.draw.circle(screen, (255, 255, 255), data['pos'], size + 8 + pulse, 2)
                
            pygame.draw.circle(screen, color, data['pos'], size)
            pygame.draw.circle(screen, (255,255,255), data['pos'], size, 2)
            if data['state'] == 'compromised': pygame.draw.circle(screen, (255,0,0), data['pos'], size+5, 1)
            screen.blit(font_large.render(name, True, (0,0,0)), (data['pos'][0]-(6 if size == 16 else 8), data['pos'][1]-12))

    
        for ant in ants:
            pygame.draw.circle(screen, ANT_SECURE if ant.is_encrypted else (255, 0, 0) if ant.compromised else ANT_UNSECURE, ant.get_pos(), 5)

   
        pygame.draw.rect(screen, PANEL_COLOR, (WIDTH - 280, 0, 280, HEIGHT))
        pygame.draw.line(screen, (100, 100, 120), (WIDTH - 280, 0), (WIDTH - 280, HEIGHT), 2)
        
        selection_text = f"Node {selected_node}" if selected_node else "None"
        selection_color = (255, 255, 255) if selected_node else (100, 100, 100)
        
        ui_lines = [
            ("SYSTEM TELEMETRY", font_large, TEXT_COLOR),
            (f"Packets Sent: {metrics['sent']}", font_small, TEXT_COLOR),
            (f"Delivered:    {metrics['delivered']}", font_small, NODE_ACTIVE),
            (f"Data Breaches: {metrics['breached']}", font_small, NODE_FAILED if metrics['breached'] > 0 else TEXT_COLOR),
            (f"Success Rate: {success_rate:.1f}%", font_small, TEXT_COLOR),
            (" ", font_small, TEXT_COLOR),
            ("SECURITY STATUS", font_large, TEXT_COLOR),
            (f"AES-256 Mode: {'ON' if metrics['encryption'] else 'OFF'}", font_small, ANT_SECURE if metrics['encryption'] else ANT_UNSECURE),
            (f"Active IDS:   {'ON' if metrics['ids_active'] else 'OFF'}", font_small, NODE_ACTIVE if metrics['ids_active'] else TEXT_COLOR),
            (" ", font_small, TEXT_COLOR),
            ("SIMULATION CONTROLS", font_large, TEXT_COLOR),
            ("[SPACE] Send Packet", font_small, TEXT_COLOR),
            ("[S] Toggle Swarm", font_small, TEXT_COLOR),
            ("[E] Toggle AES-256", font_small, TEXT_COLOR),
            ("[I] Toggle IDS", font_small, TEXT_COLOR),
            (" ", font_small, TEXT_COLOR),
            (f"SELECTED: {selection_text}", font_large, selection_color),
            ("[1] Toggle Failure", font_small, NODE_FAILED if selected_node else (100, 100, 100)),
            ("[2] Toggle Compromise", font_small, NODE_COMPROMISED if selected_node else (100, 100, 100)),
        ]
        
        y_offset = 15
        for text, font, color in ui_lines:
            screen.blit(font.render(text, True, color), (WIDTH - 260, y_offset)); y_offset += 25
            
        graph_rect = pygame.Rect(WIDTH - 260, y_offset + 10, 220, 80)
        pygame.draw.rect(screen, (15, 20, 30), graph_rect)
        pygame.draw.rect(screen, (100, 100, 120), graph_rect, 1)
        screen.blit(font_small.render("Live Success Rate", True, (150, 150, 170)), (graph_rect.x + 5, graph_rect.y + 5))
        
        points = []
        for i, val in enumerate(success_history):
            x = graph_rect.x + (i * (graph_rect.width / 50))
            y = graph_rect.bottom - ((val / 100.0) * graph_rect.height)
            points.append((x, y))
        if len(points) > 1: pygame.draw.lines(screen, NODE_ACTIVE if success_history[-1] > 90 else NODE_FAILED, False, points, 2)

        node_slider.draw(screen, font_small)
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()

if __name__ == "__main__":
    main()
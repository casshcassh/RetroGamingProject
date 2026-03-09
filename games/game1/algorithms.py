"""
Algorithm implementations for Flappy Bird and Retro Gaming System
Includes:
1. Collision Detection (Sweep and Prune, Spatial Partitioning)
2. Pathfinding (A* algorithm)
3. AI Decision Making (State Machine, Decision Tree)
4. Physics (Verlet Integration)
5. Networking (Packet handling for Bluetooth)
"""


import pygame
import math
import random
import time
from collections import defaultdict
from typing import List, Tuple, Dict, Set, Optional, Any, Union
import heapq

# ============================================================================
# COLLISION DETECTION ALGORITHMS
# ============================================================================

class CollisionDetector:
    """
    Implements multiple collision detection algorithms
    Required for the project: At least one collision detection algorithm
    """
    
    def __init__(self):
        self.collision_pairs = []
        self.spatial_grid = {}
        self.cell_size = 100  # Size of spatial grid cells
        self.stats = {
            'checks_performed': 0,
            'collisions_found': 0,
            'avg_check_time': 0
        }
    
    def aabb_collision(self, rect1: pygame.Rect, rect2: pygame.Rect) -> bool:
        """
        Axis-Aligned Bounding Box collision detection
        Time Complexity: O(1)
        
        Args:
            rect1, rect2: Pygame Rect objects with x, y, width, height
            
        Returns:
            True if rectangles overlap
        """
        self.stats['checks_performed'] += 1
        
        return (rect1.x < rect2.x + rect2.w and
                rect1.x + rect1.w > rect2.x and
                rect1.y < rect2.y + rect2.h and
                rect1.y + rect1.h > rect2.y)
    
    def circle_collision(self, x1: float, y1: float, r1: float, 
                         x2: float, y2: float, r2: float) -> bool:
        """
        Circle-based collision detection
        More accurate for round objects
        
        Args:
            x1, y1: Center of first circle
            r1: Radius of first circle
            x2, y2: Center of second circle
            r2: Radius of second circle
        """
        distance = math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
        return distance < (r1 + r2)
    
    def pixel_perfect_collision(self, surface1: pygame.Surface, rect1: pygame.Rect,
                                 surface2: pygame.Surface, rect2: pygame.Rect) -> bool:
        """
        Pixel-perfect collision detection using masks
        More accurate but slower than AABB
        
        Args:
            surface1, surface2: Pygame surfaces with transparency
            rect1, rect2: Positions of surfaces
        """
        # Create masks from surfaces (considering transparency)
        mask1 = pygame.mask.from_surface(surface1)
        mask2 = pygame.mask.from_surface(surface2)
        
        # Get offset between rectangles
        offset_x = rect2.x - rect1.x
        offset_y = rect2.y - rect1.y
        
        # Check for overlap
        overlap_point = mask1.overlap(mask2, (offset_x, offset_y))
        
        return overlap_point is not None
    
    # ------------------------------------------------------------------------
    # SWEEP AND PRUNE ALGORITHM
    # ------------------------------------------------------------------------
    
    def sweep_and_prune(self, objects: List[Any]) -> List[Tuple[Any, Any]]:
        """
        Sweep and Prune collision detection algorithm
        Time Complexity: O(n log n) for sorting, O(n^2) worst-case for narrow phase
        
        This algorithm:
        1. Sorts objects along one axis (x-axis)
        2. Sweeps through sorted list, only checking objects that overlap on x-axis
        3. Performs full collision check on y-axis for overlapping x-axis pairs
        
        Args:
            objects: List of objects with x, y, width, height attributes
            
        Returns:
            List of colliding object pairs
        """
        start_time = time.time()
        collisions = []
        
        # Sort objects by their left edge (x coordinate) - O(n log n)
        sorted_objects = sorted(objects, key=lambda obj: obj.rect.x)
        
        # Sweep through objects - O(n^2) worst case, but usually much better
        for i in range(len(sorted_objects)):
            obj1 = sorted_objects[i]
            rect1 = obj1.rect
            
            # Check against objects that haven't been passed
            for j in range(i + 1, len(sorted_objects)):
                obj2 = sorted_objects[j]
                rect2 = obj2.rect
                
                # If obj2's left edge is beyond obj1's right edge, 
                # no further collisions for obj1 in this sweep
                if rect2.x > rect1.x + rect1.w:
                    break
                
                # Check Y-axis overlap (narrow phase)
                if (rect1.y < rect2.y + rect2.h and 
                    rect1.y + rect1.h > rect2.y):
                    collisions.append((obj1, obj2))
                    self.stats['collisions_found'] += 1
                
                self.stats['checks_performed'] += 1
        
        # Update timing stats
        elapsed = time.time() - start_time
        self.stats['avg_check_time'] = (self.stats['avg_check_time'] + elapsed) / 2
        
        return collisions
    
    # ------------------------------------------------------------------------
    # SPATIAL PARTITIONING (QUADTREE-LIKE)
    # ------------------------------------------------------------------------
    
    def spatial_hash(self, obj: Any) -> Set[Tuple[int, int]]:
        """
        Calculate which grid cells an object occupies
        
        Args:
            obj: Object with rect attribute
            
        Returns:
            Set of cell coordinates (cell_x, cell_y)
        """
        rect = obj.rect
        cells = set()
        
        # Calculate which grid cells this object covers
        start_x = int(rect.x // self.cell_size)
        end_x = int((rect.x + rect.w) // self.cell_size) + 1
        start_y = int(rect.y // self.cell_size)
        end_y = int((rect.y + rect.h) // self.cell_size) + 1
        
        for cell_x in range(start_x, end_x):
            for cell_y in range(start_y, end_y):
                cells.add((cell_x, cell_y))
        
        return cells
    
    def build_spatial_grid(self, objects: List[Any]) -> None:
        """
        Build spatial grid for efficient collision queries
        Time Complexity: O(n) for insertion
        
        Args:
            objects: List of objects to insert into grid
        """
        self.spatial_grid.clear()
        
        for obj in objects:
            cells = self.spatial_hash(obj)
            for cell in cells:
                if cell not in self.spatial_grid:
                    self.spatial_grid[cell] = []
                self.spatial_grid[cell].append(obj)
    
    def query_spatial_grid(self, obj: Any) -> List[Any]:
        """
        Query spatial grid for potential collisions
        Time Complexity: O(1) average case
        
        Args:
            obj: Object to check collisions for
            
        Returns:
            List of potential collision candidates
        """
        cells = self.spatial_hash(obj)
        candidates = []
        seen = set()
        
        for cell in cells:
            if cell in self.spatial_grid:
                for candidate in self.spatial_grid[cell]:
                    # Avoid duplicates and self
                    if id(candidate) not in seen and candidate != obj:
                        seen.add(id(candidate))
                        candidates.append(candidate)
        
        return candidates
    
    def get_stats(self) -> Dict:
        """Get collision detection statistics"""
        return self.stats.copy()


# ============================================================================
# PATHFINDING ALGORITHMS
# ============================================================================

class PathNode:
    """Node for pathfinding algorithms"""
    
    def __init__(self, x: int, y: int, walkable: bool = True):
        self.x = x
        self.y = y
        self.walkable = walkable
        self.g = float('inf')  # Cost from start
        self.h = float('inf')  # Heuristic to goal
        self.f = float('inf')  # Total cost (g + h)
        self.parent = None
    
    def __lt__(self, other):
        """For priority queue comparison"""
        return self.f < other.f
    
    def __eq__(self, other):
        return self.x == other.x and self.y == other.y
    
    def __hash__(self):
        return hash((self.x, self.y))


class AStarPathfinder:
    """
    A* Pathfinding Algorithm Implementation
    Time Complexity: O(E log V) where E is edges, V is vertices
    Space Complexity: O(V)
    
    Required for project: Pathfinding algorithm category
    """
    
    def __init__(self, width: int, height: int):
        """
        Initialize pathfinder with grid dimensions
        
        Args:
            width: Grid width in cells
            height: Grid height in cells
        """
        self.width = width
        self.height = height
        self.grid: List[List[PathNode]] = []
        self.obstacles: Set[Tuple[int, int]] = set()
        self.init_grid()
    
    def init_grid(self):
        """Initialize the grid with walkable nodes"""
        self.grid = []
        for y in range(self.height):
            row = []
            for x in range(self.width):
                row.append(PathNode(x, y))
            self.grid.append(row)
    
    def add_obstacle(self, x: int, y: int):
        """Add an obstacle at position (x, y)"""
        if 0 <= x < self.width and 0 <= y < self.height:
            self.grid[y][x].walkable = False
            self.obstacles.add((x, y))
    
    def remove_obstacle(self, x: int, y: int):
        """Remove obstacle at position (x, y)"""
        if 0 <= x < self.width and 0 <= y < self.height:
            self.grid[y][x].walkable = True
            self.obstacles.discard((x, y))
    
    def get_neighbors(self, node: PathNode) -> List[PathNode]:
        """Get walkable neighboring nodes"""
        neighbors = []
        directions = [
            (0, 1),   # down
            (1, 0),   # right
            (0, -1),  # up
            (-1, 0),  # left
            # Diagonals (optional)
            (1, 1), (1, -1), (-1, 1), (-1, -1)
        ]
        
        for dx, dy in directions:
            new_x, new_y = node.x + dx, node.y + dy
            
            # Check bounds
            if 0 <= new_x < self.width and 0 <= new_y < self.height:
                neighbor = self.grid[new_y][new_x]
                if neighbor.walkable:
                    neighbors.append(neighbor)
        
        return neighbors
    
    def heuristic(self, node: PathNode, goal: PathNode) -> float:
        """
        Calculate heuristic (estimated cost) from node to goal
        Using Euclidean distance for better diagonal movement
        
        Args:
            node: Current node
            goal: Goal node
        """
        # Euclidean distance
        return math.sqrt((node.x - goal.x) ** 2 + (node.y - goal.y) ** 2)
        
        # Alternative: Manhattan distance (for 4-direction movement)
        # return abs(node.x - goal.x) + abs(node.y - goal.y)
    
    def find_path(self, start: Tuple[int, int], goal: Tuple[int, int]) -> List[Tuple[int, int]]:
        """
        Find path from start to goal using A* algorithm
        
        Args:
            start: (x, y) start position
            goal: (x, y) goal position
            
        Returns:
            List of (x, y) positions from start to goal, empty if no path
        """
        # Validate positions
        if not (0 <= start[0] < self.width and 0 <= start[1] < self.height):
            return []
        if not (0 <= goal[0] < self.width and 0 <= goal[1] < self.height):
            return []
        
        start_node = self.grid[start[1]][start[0]]
        goal_node = self.grid[goal[1]][goal[0]]
        
        # Check if start or goal is walkable
        if not start_node.walkable or not goal_node.walkable:
            return []
        
        # Initialize open and closed sets
        open_set = []  # Priority queue
        closed_set = set()
        
        # Reset nodes
        for y in range(self.height):
            for x in range(self.width):
                self.grid[y][x].g = float('inf')
                self.grid[y][x].h = float('inf')
                self.grid[y][x].f = float('inf')
                self.grid[y][x].parent = None
        
        # Initialize start node
        start_node.g = 0
        start_node.h = self.heuristic(start_node, goal_node)
        start_node.f = start_node.h  # Since g = 0
        
        # Add start to open set
        heapq.heappush(open_set, (start_node.f, id(start_node), start_node))
        
        while open_set:
            # Get node with lowest f score
            current = heapq.heappop(open_set)[2]
            
            # Check if we reached the goal
            if current == goal_node:
                # Reconstruct path
                path = []
                while current:
                    path.append((current.x, current.y))
                    current = current.parent
                return path[::-1]  # Reverse to get start -> goal
            
            closed_set.add(current)
            
            # Check neighbors
            for neighbor in self.get_neighbors(current):
                if neighbor in closed_set:
                    continue
                
                # Calculate tentative g score
                # Diagonal movement costs more
                dx = abs(neighbor.x - current.x)
                dy = abs(neighbor.y - current.y)
                if dx == 1 and dy == 1:
                    move_cost = 1.414  # Diagonal
                else:
                    move_cost = 1.0  # Cardinal
                
                tentative_g = current.g + move_cost
                
                # If this path is better, update neighbor
                if tentative_g < neighbor.g:
                    neighbor.parent = current
                    neighbor.g = tentative_g
                    neighbor.h = self.heuristic(neighbor, goal_node)
                    neighbor.f = neighbor.g + neighbor.h
                    
                    if neighbor not in [n[2] for n in open_set]:
                        heapq.heappush(open_set, (neighbor.f, id(neighbor), neighbor))
        
        # No path found
        return []
    
    def visualize_path(self, path: List[Tuple[int, int]], 
                       screen: pygame.Surface, cell_size: int = 20):
        """
        Visualize the path on screen (for debugging)
        
        Args:
            path: List of (x, y) positions
            screen: Pygame surface to draw on
            cell_size: Size of each grid cell in pixels
        """
        # Draw grid
        for y in range(self.height):
            for x in range(self.width):
                rect = pygame.Rect(x * cell_size, y * cell_size, 
                                  cell_size, cell_size)
                
                if not self.grid[y][x].walkable:
                    # Draw obstacle
                    pygame.draw.rect(screen, (100, 100, 100), rect)
                else:
                    pygame.draw.rect(screen, (200, 200, 200), rect, 1)
        
        # Draw path
        if path:
            for i, (x, y) in enumerate(path):
                center = (x * cell_size + cell_size // 2, 
                         y * cell_size + cell_size // 2)
                
                if i == 0:
                    color = (0, 255, 0)  # Start - Green
                elif i == len(path) - 1:
                    color = (255, 0, 0)  # Goal - Red
                else:
                    color = (255, 255, 0)  # Path - Yellow
                
                pygame.draw.circle(screen, color, center, cell_size // 3)


# ============================================================================
# AI DECISION MAKING ALGORITHMS
# ============================================================================

class AIState:
    """Base class for AI states"""
    
    def __init__(self, name: str):
        self.name = name
    
    def enter(self, ai):
        """Called when entering this state"""
        pass
    
    def exit(self, ai):
        """Called when exiting this state"""
        pass
    
    def update(self, ai, dt: float) -> Optional[str]:
        """
        Update state logic
        Returns name of next state or None to stay in current state
        """
        return None


class BirdAI:
    """
    AI for controlling the bird (for demo/auto-play mode)
    Implements State Machine pattern
    
    States:
    - IDLE: Waiting for game to start
    - PREPARING: Countdown before flying
    - FLYING: Actively playing
    - CRASHED: Game over state
    """
    
    def __init__(self, difficulty: str = "medium"):
        self.state = "IDLE"
        self.states = {}
        self.difficulty = difficulty
        self.reaction_time = 0.2  # Seconds
        self.timer = 0
        self.prediction_error = 0.1  # Error margin in prediction
        
        # Set parameters based on difficulty
        self.set_difficulty(difficulty)
        
        # Initialize states
        self.init_states()
    
    def set_difficulty(self, difficulty: str):
        """Set AI difficulty level"""
        if difficulty == "easy":
            self.reaction_time = 0.4
            self.prediction_error = 0.3
        elif difficulty == "medium":
            self.reaction_time = 0.2
            self.prediction_error = 0.15
        elif difficulty == "hard":
            self.reaction_time = 0.1
            self.prediction_error = 0.05
        elif difficulty == "impossible":
            self.reaction_time = 0.05
            self.prediction_error = 0.0
    
    def init_states(self):
        """Initialize all possible states"""
        self.states = {
            "IDLE": IdleState(),
            "PREPARING": PreparingState(),
            "FLYING": FlyingState(),
            "CRASHED": CrashedState()
        }
    
    def change_state(self, new_state: str):
        """Change to a new state"""
        if self.state in self.states:
            self.states[self.state].exit(self)
        
        self.state = new_state
        self.states[new_state].enter(self)
    
    def update(self, game_state: str, bird, pipes, dt: float) -> bool:
        """
        Update AI and decide whether to flap
        
        Args:
            game_state: Current game state (MENU, PLAYING, GAMEOVER)
            bird: Bird object
            pipes: List of pipes
            dt: Delta time
            
        Returns:
            True if AI decides to flap
        """
        # Update timer
        self.timer += dt
        
        # Update current state
        if self.state in self.states:
            next_state = self.states[self.state].update(self, bird, pipes, dt)
            if next_state:
                self.change_state(next_state)
        
        # Decision logic
        return self.should_flap(bird, pipes)
    
    def should_flap(self, bird, pipes) -> bool:
        """
        Decide whether to flap based on game state
        This implements a simple decision tree
        """
        if self.state != "FLYING":
            return False
        
        # Find the next pipe
        next_pipe = None
        for pipe in pipes:
            if pipe.x + pipe.width > bird.x:
                next_pipe = pipe
                break
        
        if not next_pipe:
            return False
        
        # Decision tree for flapping
        # Level 1: Check distance to pipe
        distance_to_pipe = next_pipe.x - bird.x
        
        if distance_to_pipe > 200:
            # Far from pipe - maintain steady flight
            return False
        
        elif distance_to_pipe > 100:
            # Medium distance - prepare for pipe
            # Predict position at pipe entry
            time_to_pipe = distance_to_pipe / PIPE_SPEED
            predicted_y = bird.y + bird.velocity * time_to_pipe + 0.5 * GRAVITY * time_to_pipe ** 2
            
            # Add prediction error
            predicted_y += random.uniform(-self.prediction_error * 100, 
                                         self.prediction_error * 100)
            
            # Check if we need to adjust
            pipe_center = next_pipe.gap_y + PIPE_GAP // 2
            if abs(predicted_y - pipe_center) > 50:
                return predicted_y > pipe_center
        
        else:
            # Very close to pipe - precise adjustments
            time_to_pipe = max(0.1, distance_to_pipe / PIPE_SPEED)
            predicted_y = bird.y + bird.velocity * time_to_pipe
            
            # Check if we'll hit the pipe
            if predicted_y < next_pipe.gap_y + 20:
                return False  # Too high, don't flap (let gravity do work)
            elif predicted_y > next_pipe.gap_y + PIPE_GAP - 20:
                return True  # Too low, flap to go up
        
        return False


class IdleState(AIState):
    """IDLE state - waiting for game to start"""
    
    def __init__(self):
        super().__init__("IDLE")
    
    def enter(self, ai):
        ai.timer = 0
    
    def update(self, ai, bird, pipes, dt) -> Optional[str]:
        if ai.timer > 1.0:
            return "PREPARING"
        return None


class PreparingState(AIState):
    """PREPARING state - countdown before flying"""
    
    def __init__(self):
        super().__init__("PREPARING")
    
    def enter(self, ai):
        ai.timer = 0
    
    def update(self, ai, bird, pipes, dt) -> Optional[str]:
        ai.timer += dt
        if ai.timer > 1.0:
            return "FLYING"
        return None


class FlyingState(AIState):
    """FLYING state - actively playing"""
    
    def __init__(self):
        super().__init__("FLYING")
    
    def update(self, ai, bird, pipes, dt) -> Optional[str]:
        if not bird.alive:
            return "CRASHED"
        return None


class CrashedState(AIState):
    """CRASHED state - game over"""
    
    def __init__(self):
        super().__init__("CRASHED")
    
    def enter(self, ai):
        ai.timer = 0
    
    def update(self, ai, bird, pipes, dt) -> Optional[str]:
        ai.timer += dt
        if ai.timer > 2.0:
            return "IDLE"
        return None


# ============================================================================
# PHYSICS ALGORITHMS
# ============================================================================

class VerletIntegrator:
    """
    Verlet Integration for physics simulation
    More stable than Euler integration for spring-like motion
    
    Formula: x(t+dt) = 2x(t) - x(t-dt) + a(t) * dt^2
    """
    
    def __init__(self):
        self.positions = {}  # Store previous positions
        self.accelerations = {}
    
    def integrate(self, obj_id: str, current_pos: float, 
                  acceleration: float, dt: float) -> float:
        """
        Perform Verlet integration step
        
        Args:
            obj_id: Unique identifier for object
            current_pos: Current position
            acceleration: Current acceleration
            dt: Delta time
            
        Returns:
            New position
        """
        if obj_id not in self.positions:
            # First step - use Euler for initialization
            self.positions[obj_id] = current_pos
            return current_pos
        
        prev_pos = self.positions[obj_id]
        
        # Verlet integration
        new_pos = (2 * current_pos - prev_pos + 
                  acceleration * dt * dt)
        
        # Store for next iteration
        self.positions[obj_id] = current_pos
        
        return new_pos
    
    def reset(self, obj_id: str):
        """Reset integration for an object"""
        if obj_id in self.positions:
            del self.positions[obj_id]


# ============================================================================
# NETWORKING ALGORITHMS (for Bluetooth)
# ============================================================================

class Packet:
    """Network packet for Bluetooth communication"""
    
    def __init__(self, packet_type: str, data: Any, sender_id: str):
        self.packet_type = packet_type  # 'score', 'message', 'game', etc.
        self.data = data
        self.sender_id = sender_id
        self.timestamp = time.time()
        self.packet_id = f"{sender_id}_{self.timestamp}_{random.randint(1000, 9999)}"  # Fixed: use self.timestamp
        self.checksum = self.calculate_checksum()
    
    def calculate_checksum(self) -> str:
        """Calculate checksum for data verification"""
        data_str = f"{self.packet_type}{self.data}{self.sender_id}{self.timestamp}"
        return str(hash(data_str) % 10000)  # Simple hash for demo
    
    def verify(self) -> bool:
        """Verify packet integrity"""
        return self.checksum == self.calculate_checksum()
    
    def serialize(self) -> str:
        """Convert packet to string for transmission"""
        return f"{self.packet_id}|{self.packet_type}|{self.sender_id}|{self.timestamp}|{self.checksum}|{self.data}"
    
    @classmethod
    def deserialize(cls, packet_str: str):
        """Create packet from string"""
        parts = packet_str.split('|')
        if len(parts) >= 6:
            packet = cls(parts[1], parts[5], parts[2])
            packet.packet_id = parts[0]
            packet.timestamp = float(parts[3])
            packet.checksum = parts[4]
            return packet
        return None

class PacketHandler:
    """
    Handles packet verification and processing for Bluetooth
    Implements sliding window protocol for reliable transmission
    """
    
    def __init__(self, max_window_size: int = 5):
        self.window_size = max_window_size
        self.received_packets = {}
        self.expected_seq = 0
        self.send_queue = []
        self.ack_queue = []
        self.retry_count = {}
        self.max_retries = 3
    
    def prepare_packet(self, packet: Packet) -> bytes:
        """Prepare packet for transmission with sequence number"""
        seq_num = self.expected_seq
        data = packet.serialize()
        return f"{seq_num}:{data}".encode()
    
    def process_received(self, data: bytes) -> Optional[Packet]:
        """
        Process received data with verification
        Implements sliding window and retransmission
        """
        try:
            data_str = data.decode()
            seq_num, packet_str = data_str.split(':', 1)
            seq_num = int(seq_num)
            
            packet = Packet.deserialize(packet_str)
            
            if packet and packet.verify():
                # Check if within window
                if seq_num >= self.expected_seq:
                    self.received_packets[seq_num] = packet
                    
                    # Move window forward
                    while self.expected_seq in self.received_packets:
                        del self.received_packets[self.expected_seq]
                        self.expected_seq += 1
                    
                    return packet
            
            return None
            
        except Exception as e:
            print(f"Error processing packet: {e}")
            return None
    
    def request_retransmission(self, seq_num: int):
        """Request retransmission of lost packet"""
        if seq_num not in self.retry_count:
            self.retry_count[seq_num] = 0
        
        if self.retry_count[seq_num] < self.max_retries:
            self.retry_count[seq_num] += 1
            return True
        
        return False


# ============================================================================
# DECISION TREE IMPLEMENTATION
# ============================================================================

class DecisionNode:
    """Node in a decision tree"""
    
    def __init__(self, condition=None, true_branch=None, false_branch=None, action=None):
        self.condition = condition  # Function that returns boolean
        self.true_branch = true_branch
        self.false_branch = false_branch
        self.action = action  # Action to take if leaf node
    
    def evaluate(self, context) -> Any:
        """Evaluate the decision tree"""
        if self.action is not None:
            # Leaf node - perform action
            return self.action(context)
        
        # Decision node - evaluate condition
        if self.condition(context):
            return self.true_branch.evaluate(context)
        else:
            return self.false_branch.evaluate(context)


class FlappyDecisionTree:
    """
    Decision tree for Flappy Bird AI
    Alternative to state machine
    """
    
    def __init__(self):
        self.root = self.build_tree()
    
    def build_tree(self):
        """Build the decision tree"""
        # Leaf nodes (actions)
        def flap_action(context):
            return True
        
        def wait_action(context):
            return False
        
        def prepare_action(context):
            # Countdown before starting
            context['prepare_timer'] = context.get('prepare_timer', 0) + context['dt']
            if context['prepare_timer'] > 1.0:
                context['ready'] = True
            return False
        
        # Decision nodes
        # Level 1: Check if game is playing
        def is_playing(context):
            return context.get('game_state') == "PLAYING"
        
        # Level 2: Check if bird is alive
        def is_alive(context):
            return context['bird'].alive
        
        # Level 3: Check if there's a pipe
        def has_pipe(context):
            return len(context['pipes']) > 0
        
        # Level 4: Check distance to pipe
        def is_pipe_close(context):
            bird = context['bird']
            pipes = context['pipes']
            
            for pipe in pipes:
                if pipe.x + pipe.width > bird.x:
                    distance = pipe.x - bird.x
                    return distance < 150
            return False
        
        # Level 5: Check vertical position
        def is_too_low(context):
            bird = context['bird']
            pipes = context['pipes']
            
            for pipe in pipes:
                if pipe.x + pipe.width > bird.x:
                    pipe_bottom = pipe.gap_y + PIPE_GAP
                    return bird.y + bird.height > pipe_bottom - 30
            return False
        
        def is_too_high(context):
            bird = context['bird']
            pipes = context['pipes']
            
            for pipe in pipes:
                if pipe.x + pipe.width > bird.x:
                    return bird.y < pipe.gap_y + 30
            return False
        
        # Build tree
        return DecisionNode(
            condition=is_playing,
            true_branch=DecisionNode(
                condition=is_alive,
                true_branch=DecisionNode(
                    condition=has_pipe,
                    true_branch=DecisionNode(
                        condition=is_pipe_close,
                        true_branch=DecisionNode(
                            condition=is_too_low,
                            true_branch=DecisionNode(action=flap_action),
                            false_branch=DecisionNode(
                                condition=is_too_high,
                                true_branch=DecisionNode(action=wait_action),
                                false_branch=DecisionNode(action=wait_action)
                            )
                        ),
                        false_branch=DecisionNode(action=wait_action)
                    ),
                    false_branch=DecisionNode(action=wait_action)
                ),
                false_branch=DecisionNode(action=prepare_action)
            ),
            false_branch=DecisionNode(action=wait_action)
        )
    
    def decide(self, context) -> bool:
        """Make a decision based on current context"""
        return self.root.evaluate(context)


# Export constants needed for algorithms
PIPE_SPEED = 200
PIPE_GAP = 200
GRAVITY = 1000

# For testing
if __name__ == "__main__":
    # Test collision detector
    detector = CollisionDetector()
    print("Collision Detector initialized")
    
    # Test A* pathfinder
    pathfinder = AStarPathfinder(10, 10)
    pathfinder.add_obstacle(5, 5)
    pathfinder.add_obstacle(5, 6)
    path = pathfinder.find_path((0, 0), (9, 9))
    print(f"A* Path found: {path}")
    
    # Test AI decision tree
    ai_tree = FlappyDecisionTree()
    print("Decision Tree initialized")
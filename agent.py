import torch
import numpy as np
import random
from collections import deque
from snake_game import SnakeGameAI,Direction,Point
from model import Linear_Qnet,QTrainer

MAX_MEMORY=100_000
BATCH_SIZE=1000
LR=0.001

class Agent:
    def __init__(self):
        self.n_games=0
        self.memory=deque(maxlen=MAX_MEMORY)
        self.epsilon=0 #the randomness,the ratio of exploring for new methods and repeating the same tasks 
        self.gamma=0.9  #the discount rate
        self.model=Linear_Qnet(11,256,3)
        self.Trainer=QTrainer(self.model,lr=LR,gamma=self.gamma)
    def Game_State(self,game):
        head=game.snake[0]

        point_l=Point(head.x-20,head.y)
        point_r=Point(head.x+20,head.y)
        point_u=Point(head.x,head.y-20)
        point_d=Point(head.x,head.y+20)

        dir_l=game.Direction==Direction.LEFT
        dir_r=game.Direction==Direction.RIGHT
        dir_u=game.Direction==Direction.UP
        dir_d=game.Direction==Direction.DOWN

        state=[
            #danger straight
            (dir_r and game.is_collision(point_r))or
            (dir_l and game.is_collision(point_l))or
            (dir_u and game.is_collision(point_u))or
            (dir_d and game.is_collision(point_d)),
            
            #danger right
            (dir_u and game.is_collision(point_r))or
            (dir_d and game.is_collision(point_l))or
            (dir_l and game.is_collision(point_u))or
            (dir_r and game.is_collision(point_d)),

            #danger left
            (dir_d and game.is_collision(point_r))or
            (dir_u and game.is_collision(point_l))or
            (dir_r and game.is_collision(point_u))or
            (dir_l and game.is_collision(point_d)),

            #move direction
            dir_l,
            dir_r,
            dir_u,
            dir_d,

            #food location
            game.food.x<game.head.x,
            game.food.x>game.head.x,
            game.food.y<game.head.y,
            game.food.y>game.head.y,
        ]
        return np.array(state,dtype=int)


    def Remember(self,state,action,reward,next_state,Game_Over):
        self.memory.append((state,action,reward,next_state,Game_Over))#deque pops left is max memory is reached

    def Train_long_memory(self):
        if len(self.memory)>BATCH_SIZE:
            mini_sample=random.sample(self.memory,BATCH_SIZE)
        else:
            mini_sample=self.memory
        states,actions,rewards,next_states,Game_Overs=zip(*mini_sample)
        self.Trainer.train_step(states,actions,rewards,next_states,Game_Overs)
        
    def Train_short_memory(self,state,action,reward,next_state,Game_Over):
        self.Trainer.train_step(state,action,reward,next_state,Game_Over)
    def Get_Action(self,state):
        self.epsilon=80-self.n_games
        Final_move=[0,0,0]
        if random.randint(0,200)<self.epsilon:
            move=random.randint(0,2)
            Final_move[move]=1
        else:
            state0=torch.tensor(state,dtype=torch.float)
            prediction=self.model(state0)
            move=torch.argmax(prediction).item()
            Final_move[move]=1
        return Final_move
def train():
    plot_scores=[]
    Mean_scores=[]
    Total_scores=0
    Record=0
    agent=Agent()
    game=SnakeGameAI()

    while True:
        # get the state of the game
        old_state=agent.Game_State(game)

        #gets the last move
        final_move=agent.Get_Action(old_state)

        #perform and move and get the new state
        reward,Game_Over,score=game.playstep(final_move)
        new_state=agent.Game_State(game)

        #train the short memory
        agent.Train_short_memory(old_state,final_move,reward,Game_Over)

        #remember
        agent.Remember(old_state,final_move,reward,Game_Over)

        if Game_Over:
            #train long memory
            game.reset()
            agent.n_games+=1
            agent.Train_long_memory()
            if score>Record:
                Record=score
                agent.model.save()

            print(f"Games: {agent.n_games} score: {score} record: {Record}")



if __name__=="__main__":
    train()
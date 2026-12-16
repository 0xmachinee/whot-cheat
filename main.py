from whot_engine.cli import game_loop, setup_game, show_prediction, show_state

state = setup_game()
show_state(state)
show_prediction(state)
game_loop(state)

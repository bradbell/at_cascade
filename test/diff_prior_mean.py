# SPDX-License-Identifier: AGPL-3.0-or-later
# SPDX-FileCopyrightText: University of Washington <https://www.washington.edu>
# SPDX-FileContributor: 2026 Joseph Wagner
# ----------------------------------------------------------------------------
# Test case where the dage and dtime priors have lower and upper limits and
# the corresponding differences in the fit are between those limits.
# This makes sure that the mean used for a shifted difference prior
# is the difference in the fit (and not one of the limits).
# ----------------------------------------------------------------------------
# imports
import sys
import os
import copy
import dismod_at
#
# import at_cascade with a preference current directory version
current_directory = os.getcwd()
if os.path.isfile( current_directory + '/at_cascade/__init__.py' ) :
    sys.path.insert(0, current_directory)
import at_cascade
# -----------------------------------------------------------------------------
# global variables
# -----------------------------------------------------------------------------
#
# fit_goal_set
fit_goal_set = { 'n0' }
#
# age_grid, time_grid
age_grid  = [ 0.0, 100.0 ]
time_grid = [ 2000.0, 2020.0 ]
#
# iota_mean
# mean of the value prior for iota at each (age_id, time_id)
iota_mean = {
    (0, 0) : 0.010 ,
    (0, 1) : 0.015 ,
    (1, 0) : 0.020 ,
    (1, 1) : 0.025 ,
}
#
# diff_lower, diff_upper
# limits for the dage and dtime priors. The differences in iota_mean,
# 0.01 in age and 0.005 in time, are between these limits.
diff_lower = -1.0
diff_upper = +1.0
# ----------------------------------------------------------------------------
# functions
# ----------------------------------------------------------------------------
def root_node_db(file_name) :
    #
    # prior_table
    prior_table = list()
    for (age_id, time_id) in iota_mean :
        prior_table.append(
            {   'name':    f'parent_iota_value_prior_{age_id}_{time_id}',
                'density': 'uniform',
                'lower':   1e-5,
                'upper':   1.0,
                'mean':    iota_mean[ (age_id, time_id) ],
            }
        )
    for name in [ 'parent_dage_prior', 'parent_dtime_prior' ] :
        prior_table.append(
            {   'name':    name,
                'density': 'uniform',
                'lower':   diff_lower,
                'upper':   diff_upper,
                'mean':    0.0,
            }
        )
    #
    # smooth_table
    smooth_table = list()
    #
    # parent_iota_smooth
    def fun(a, t) :
        age_id  = age_grid.index(a)
        time_id = time_grid.index(t)
        value_prior = f'parent_iota_value_prior_{age_id}_{time_id}'
        return (value_prior, 'parent_dage_prior', 'parent_dtime_prior')
    smooth_table.append({
        'name':       'parent_iota_smooth',
        'age_id':     range( len(age_grid) ),
        'time_id':    range( len(time_grid) ),
        'fun':        fun,
    })
    # node_table
    node_table = [
        { 'name':'n0',        'parent':''   },
    ]
    #
    # rate_table
    rate_table = [ {
            'name':           'iota',
            'parent_smooth':  'parent_iota_smooth',
    } ]
    #
    # covariate_table
    covariate_table = list()
    #
    # mulcov_table
    mulcov_table = list()
    #
    # subgroup_table
    subgroup_table = [ {'subgroup': 'world', 'group':'world'} ]
    #
    # integrand_table
    integrand_table = [
        {'name': 'Sincidence'},
    ]
    #
    # avgint_table
    avgint_table = list()
    #
    # data_table
    data_table = list()
    row = {
        'subgroup':     'world',
        'weight':       '',
        'density':      'gaussian',
        'hold_out':     False,
        'integrand':    'Sincidence',
        'node':         'n0',
    }
    for (age_id, time_id) in iota_mean :
        row['age_lower']  = age_grid[age_id]
        row['age_upper']  = age_grid[age_id]
        row['time_lower'] = time_grid[time_id]
        row['time_upper'] = time_grid[time_id]
        row['meas_value'] = iota_mean[ (age_id, time_id) ]
        row['meas_std']   = iota_mean[ (age_id, time_id) ] * 1e-3
        #
        data_table.append( copy.copy(row) )
    #
    # weight table:
    weight_table = list()
    #
    # nslist_table
    nslist_table = dict()
    #
    # option_table
    option_table = [
        { 'name':'parent_node_name',      'value':'n0'},
        { 'name':'rate_case',             'value':'iota_pos_rho_zero'},
        { 'name':'max_num_iter_fixed',    'value':'0'},
    ]
    # ----------------------------------------------------------------------
    # create database
    dismod_at.create_database(
        file_name,
        age_grid,
        time_grid,
        integrand_table,
        node_table,
        subgroup_table,
        weight_table,
        covariate_table,
        avgint_table,
        data_table,
        prior_table,
        smooth_table,
        nslist_table,
        rate_table,
        mulcov_table,
        option_table
    )
# ----------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------
def main() :
    # -------------------------------------------------------------------------
    # result_dir
    result_dir = 'build/test'
    at_cascade.empty_directory(result_dir)
    #
    # root_database
    root_database       = f'{result_dir}/root.db'
    root_node_db(root_database)
    #
    # Create all_node.db
    all_node_database = f'{result_dir}/all_node.db'
    option_all        = {
        'result_dir'                : result_dir,
        'root_node_name'            : 'n0',
        'root_database'        : root_database,
    }
    at_cascade.create_all_node_db(
        all_node_database       = all_node_database,
        option_all              = option_all,
    )
    #
    # root_node_dir
    root_node_dir = f'{result_dir}/n0'
    os.mkdir(root_node_dir)
    #
    # cascade starting at root node
    # The priors in n0/dismod.db are shifted using the no_ode fit.
    # max_num_iter_fixed is zero, hence the no_ode fit is equal to iota_mean.
    at_cascade.cascade_root_node(
        all_node_database  = all_node_database ,
        fit_goal_set       = fit_goal_set,
        no_ode_fit         = True,
    )
    #
    # smooth_grid_table, prior_table
    fit_database      = f'{result_dir}/n0/dismod.db'
    connection        = dismod_at.create_connection(
        fit_database, new = False, readonly = True
    )
    smooth_grid_table = dismod_at.get_table_dict(connection, 'smooth_grid')
    prior_table       = dismod_at.get_table_dict(connection, 'prior')
    connection.close()
    #
    # check
    n_dage  = 0
    n_dtime = 0
    for grid_row in smooth_grid_table :
        age_id  = grid_row['age_id']
        time_id = grid_row['time_id']
        value   = iota_mean[ (age_id, time_id) ]
        #
        # dage_prior
        if age_id + 1 < len(age_grid) :
            prior_row = prior_table[ grid_row['dage_prior_id'] ]
            check     = iota_mean[ (age_id + 1, time_id) ] - value
            assert prior_row['lower'] == diff_lower
            assert prior_row['upper'] == diff_upper
            assert abs( 1.0 - prior_row['mean'] / check ) < 1e-6
            n_dage += 1
        #
        # dtime_prior
        if time_id + 1 < len(time_grid) :
            prior_row = prior_table[ grid_row['dtime_prior_id'] ]
            check     = iota_mean[ (age_id, time_id + 1) ] - value
            assert prior_row['lower'] == diff_lower
            assert prior_row['upper'] == diff_upper
            assert abs( 1.0 - prior_row['mean'] / check ) < 1e-6
            n_dtime += 1
    assert n_dage  == len(time_grid)
    assert n_dtime == len(age_grid)
#
if __name__ == '__main__' :
    main()
    print('diff_prior_mean: OK')

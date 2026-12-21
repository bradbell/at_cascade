# SPDX-License-Identifier: AGPL-3.0-or-later
# SPDX-FileCopyrightText: University of Washington <https://www.washington.edu>
# SPDX-FileContributor: 2026 Joseph Wagner
# ----------------------------------------------------------------------------
# Test that the standard deviation in a child value prior comes from
# the parent's posterior samples for the same grid point as the value prior.
# It used to come from the samples for the next time (or next age) grid point.
# ----------------------------------------------------------------------------
# imports
import sys
import os
import numpy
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
fit_goal_set = { 'n1' }
#
# age_grid, time_grid
age_grid  = [ 0.0, 100.0 ]
time_grid = [ 2000.0, 2020.0 ]
#
# iota_true
# value of iota, for all the nodes, at each (age_id, time_id)
iota_true = {
    (0, 0) : 0.010 ,
    (0, 1) : 0.020 ,
    (1, 0) : 0.030 ,
    (1, 1) : 0.060 ,
}
#
# shift_prior_std_factor
shift_prior_std_factor = 2.0
# ----------------------------------------------------------------------------
# functions
# ----------------------------------------------------------------------------
def root_node_db(file_name) :
    #
    # prior_table
    prior_table = [
        {   'name':    'parent_iota_value_prior',
            'density': 'gaussian',
            'lower':   1e-5,
            'upper':   1.0,
            'mean':    0.02,
            'std':     1.0,
        },{
            'name':    'parent_diff_prior',
            'density': 'gaussian',
            'mean':    0.0,
            'std':     1.0,
        }
    ]
    #
    # smooth_table
    def fun(a, t) :
        return (
            'parent_iota_value_prior', 'parent_diff_prior', 'parent_diff_prior'
        )
    smooth_table = [ {
        'name':       'parent_iota_smooth',
        'age_id':     range( len(age_grid) ),
        'time_id':    range( len(time_grid) ),
        'fun':        fun,
    } ]
    #
    # node_table
    node_table = [
        { 'name':'n0',        'parent':''   },
        { 'name':'n1',        'parent':'n0' },
        { 'name':'n2',        'parent':'n0' },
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
    # The measurement standard deviation is 10 percent of the value, so the
    # posterior standard deviation at a grid point is much smaller than
    # the difference between that grid point and the next grid point.
    data_table = list()
    for node in [ 'n1', 'n2' ] :
        for (age_id, time_id) in iota_true :
            meas_value = iota_true[ (age_id, time_id) ]
            row = {
                'subgroup':     'world',
                'weight':       '',
                'density':      'gaussian',
                'hold_out':     False,
                'integrand':    'Sincidence',
                'node':         node,
                'age_lower':    age_grid[age_id],
                'age_upper':    age_grid[age_id],
                'time_lower':   time_grid[time_id],
                'time_upper':   time_grid[time_id],
                'meas_value':   meas_value,
                'meas_std':     meas_value / 10.0,
            }
            data_table.append( row )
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
        { 'name':'random_seed',           'value':'12345'},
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
        'root_database'             : root_database,
        'shift_prior_std_factor'    : shift_prior_std_factor,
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
    at_cascade.cascade_root_node(
        all_node_database  = all_node_database ,
        fit_goal_set       = fit_goal_set,
        no_ode_fit         = False,
    )
    #
    # node_table
    connection   = dismod_at.create_connection(
        root_database, new = False, readonly = True
    )
    node_table   = dismod_at.get_table_dict(connection, 'node')
    connection.close()
    #
    # avgint_table, predict_fit_var_table, predict_sample_table
    # predictions, for the children of n0, using the fit for n0
    fit_database = f'{result_dir}/n0/dismod.db'
    connection   = dismod_at.create_connection(
        fit_database, new = False, readonly = True
    )
    avgint_table          = dismod_at.get_table_dict(
        connection, 'c_shift_avgint'
    )
    predict_fit_var_table = dismod_at.get_table_dict(
        connection, 'c_shift_predict_fit_var'
    )
    predict_sample_table  = dismod_at.get_table_dict(
        connection, 'c_shift_predict_sample'
    )
    connection.close()
    #
    # fit_var, sample
    # fit value and posterior samples for n1 at each (age_id, time_id)
    fit_var = dict()
    sample  = dict()
    for (table, single) in [
        (predict_fit_var_table, True), (predict_sample_table, False)
    ] :
        for predict_row in table :
            avgint_row = avgint_table[ predict_row['avgint_id'] ]
            node_name  = node_table[ avgint_row['node_id'] ]['node_name']
            if node_name == 'n1' :
                key = ( avgint_row['c_age_id'], avgint_row['c_time_id'] )
                if single :
                    fit_var[key] = predict_row['avg_integrand']
                else :
                    if key not in sample :
                        sample[key] = list()
                    sample[key].append( predict_row['avg_integrand'] )
    #
    # smooth_grid_table, prior_table
    # priors for n1 created using the fit for n0
    shift_database    = f'{result_dir}/n0/n1/dismod.db'
    connection        = dismod_at.create_connection(
        shift_database, new = False, readonly = True
    )
    smooth_grid_table = dismod_at.get_table_dict(connection, 'smooth_grid')
    prior_table       = dismod_at.get_table_dict(connection, 'prior')
    connection.close()
    #
    # check
    assert len(smooth_grid_table) == len(iota_true)
    for grid_row in smooth_grid_table :
        key       = ( grid_row['age_id'], grid_row['time_id'] )
        prior_row = prior_table[ grid_row['value_prior_id'] ]
        #
        # mean
        mean = fit_var[key]
        assert abs( 1.0 - prior_row['mean'] / mean ) < 1e-10
        #
        # std
        check = shift_prior_std_factor * numpy.std(sample[key], mean = mean)
        if abs( 1.0 - prior_row['std'] / check ) > 1e-6 :
            print( f'(age_id, time_id) = {key}' )
            print( f'value prior std   = {prior_row["std"]}' )
            print( f'check             = {check}' )
            assert False
#
if __name__ == '__main__' :
    main()
    print('child_prior_std: OK')

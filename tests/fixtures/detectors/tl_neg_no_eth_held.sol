// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract NoEth {
    function tip(address payable to) external { to.transfer(0); }
}

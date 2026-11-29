// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// VULNERABLE: ERC20 transfer return value ignored while accounting is updated.
interface IERC20 {
    function transfer(address to, uint256 amount) external returns (bool);
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
}
contract TokenVault {
    IERC20 public token;
    mapping(address => uint256) public balances;
    constructor(IERC20 t) { token = t; }
    function deposit(uint256 amount) external {
        token.transferFrom(msg.sender, address(this), amount);
        balances[msg.sender] += amount;
    }
    function withdraw(uint256 amount) external {
        balances[msg.sender] -= amount;
        token.transfer(msg.sender, amount);
    }
}
